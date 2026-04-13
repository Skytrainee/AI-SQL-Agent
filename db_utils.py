"""
SQLite 连接、Schema 自省与安全查询执行。
"""
from __future__ import annotations

import json
import re
import sqlite3
from collections import defaultdict
from pathlib import Path
from typing import Any

# 数据库文件位于项目根目录（与本文件同级目录）
DB_PATH = Path(__file__).resolve().parent / "ecommerce.db"


def get_connection() -> sqlite3.Connection:
    """创建到本地 ecommerce.db 的连接（用于只读查询时可配合 validate_select_only 使用）。"""
    if not DB_PATH.is_file():
        raise FileNotFoundError(f"未找到数据库文件: {DB_PATH}")
    conn = sqlite3.connect(str(DB_PATH), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def list_user_tables(conn: sqlite3.Connection) -> list[str]:
    """返回所有用户表名（排除 sqlite_ 内部表）。"""
    cur = conn.execute(
        """
        SELECT name FROM sqlite_master
        WHERE type = 'table' AND name NOT LIKE 'sqlite_%'
        ORDER BY name
        """
    )
    return [row[0] for row in cur.fetchall()]


def table_columns(conn: sqlite3.Connection, table: str) -> list[dict[str, Any]]:
    """返回某表的 PRAGMA table_info 结果列表。"""
    cur = conn.execute(f'PRAGMA table_info("{table}")')
    cols = []
    for row in cur.fetchall():
        cols.append(
            {
                "cid": row[0],
                "name": row[1],
                "type": row[2],
                "notnull": bool(row[3]),
                "default_value": row[4],
                "pk": bool(row[5]),
            }
        )
    return cols


def build_schema_for_llm(conn: sqlite3.Connection) -> str:
    """
    将当前库中所有用户表的建表信息整理成一段文本，供 LLM 生成 SQL 时参考。
    仅包含真实存在的表名与字段名。
    """
    lines: list[str] = []
    tables = list_user_tables(conn)
    if not tables:
        return "(数据库中暂无用户表)"

    for t in tables:
        lines.append(f"表 `{t}`:")
        for c in table_columns(conn, t):
            pk = " PRIMARY KEY" if c["pk"] else ""
            nn = " NOT NULL" if c["notnull"] else ""
            lines.append(f"  - {c['name']} ({c['type'] or 'ANY'}){pk}{nn}")
        lines.append("")
    return "\n".join(lines).strip()


def get_schema_sections_for_ui(conn: sqlite3.Connection) -> list[tuple[str, list[dict[str, Any]]]]:
    """侧边栏展示用：[(表名, 字段信息列表), ...]。"""
    result = []
    for t in list_user_tables(conn):
        result.append((t, table_columns(conn, t)))
    return result


def validate_select_only(sql: str) -> tuple[bool, str]:
    """
    校验 SQL 是否为安全的只读查询：单条 SELECT / WITH ... SELECT，禁止 DML/DDL 等。
    返回 (是否通过, 错误说明)。
    """
    if not sql or not str(sql).strip():
        return False, "SQL 为空"

    s = str(sql).strip().rstrip(";").strip()
    if not s:
        return False, "SQL 为空"

    # 禁止多条语句（简单按分号检测）
    if ";" in s:
        return False, "不允许包含分号或多条 SQL 语句"

    head = s.lstrip()
    hu = head.upper()
    if not (hu.startswith("SELECT") or hu.startswith("WITH")):
        return False, "仅允许 SELECT（或 WITH ... SELECT）查询"

    # 保守黑名单：避免 INSERT/UPDATE/ATTACH 等出现在语句中
    dangerous = re.compile(
        r"\b(INSERT|UPDATE|DELETE|DROP|CREATE|ALTER|TRUNCATE|ATTACH|DETACH|PRAGMA|VACUUM|REINDEX)\b",
        re.IGNORECASE,
    )
    if dangerous.search(s):
        return False, "SQL 中包含不允许的关键字"

    return True, ""


def execute_select(conn: sqlite3.Connection, sql: str) -> tuple[list[str], list[tuple[Any, ...]]]:
    """
    执行查询并返回 (列名列表, 行元组列表)。
    调用前应已通过 validate_select_only。
    """
    cur = conn.execute(sql)
    rows = cur.fetchall()
    columns = [d[0] for d in cur.description] if cur.description else []
    # sqlite3.Row 转 tuple 便于 Streamlit 展示
    data = [tuple(row) for row in rows]
    return columns, data


def execute_category_sales_via_python() -> tuple[list[str], list[tuple[Any, ...]]]:
    """
    在无 JSON1（无 json_each / json_extract）的 SQLite 上，用 Python 解析 orders.items_json，
    按 products.category 汇总销量。与离线预设「按类目汇总件数」语义一致。
    """
    conn = get_connection()
    try:
        pid_cat: dict[int, str] = {}
        for row in conn.execute("SELECT id, category FROM products"):
            pid_cat[int(row[0])] = str(row[1])

        totals: defaultdict[str, int] = defaultdict(int)
        for row in conn.execute(
            "SELECT items_json FROM orders WHERE status NOT IN ('cancelled')"
        ):
            js = row[0]
            if js is None or not str(js).strip():
                continue
            try:
                items = json.loads(js)
            except (json.JSONDecodeError, TypeError):
                continue
            if not isinstance(items, list):
                continue
            for it in items:
                if not isinstance(it, dict):
                    continue
                pid = it.get("product_id")
                if pid is None:
                    continue
                try:
                    qty = int(it.get("qty") or 0)
                except (TypeError, ValueError):
                    qty = 0
                try:
                    cat = pid_cat.get(int(pid))
                except (TypeError, ValueError):
                    cat = None
                if cat is not None and qty > 0:
                    totals[cat] += qty

        ordered = sorted(totals.items(), key=lambda kv: (-kv[1], kv[0]))
        columns = ["product_category", "total_qty_sold"]
        rows = [(c, n) for c, n in ordered]
        return columns, rows
    finally:
        conn.close()
