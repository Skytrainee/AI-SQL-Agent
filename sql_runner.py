"""
对用户 SQL 做安全校验并执行（只读 SELECT）。

扩展建议：
- 与 hooks.detect_sql_risks 联动，在 validate 通过后追加业务风险提示。
- 查询超时 / 行数限制：在 execute_select 外包一层 cursor 或设置 progress handler。
"""
from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from typing import Any

from db_utils import (
    execute_category_sales_via_python,
    execute_select,
    get_connection,
    validate_select_only,
)


@dataclass
class QueryExecutionResult:
    """SQL 执行结果封装，便于 UI 与后续「结果总结」模块消费。"""

    ok: bool
    columns: list[str]
    rows: list[tuple[Any, ...]]
    validation_error: str | None = None
    execution_error: str | None = None


def _is_json_sqlite_error(msg: str) -> bool:
    m = msg.lower()
    return (
        "json_each" in m
        or "json_extract" in m
        or "json_tree" in m
        or "no such function: json" in m
    )


def execute_user_sql(sql: str, preset_id: str | None = None) -> QueryExecutionResult:
    """
    先校验仅允许 SELECT，再执行；失败时返回结构化错误信息。

    对离线预设 ``sales_by_category``：若当前 Python 自带的 SQLite 未编译 JSON1，
    SQL 会报 ``no such table: json_each`` / ``no such function: json_extract``，
    此时自动改用 Python 解析 items_json（仅该预设，避免误替代任意失败查询）。
    """
    ok, err = validate_select_only(sql)
    if not ok:
        return QueryExecutionResult(
            ok=False,
            columns=[],
            rows=[],
            validation_error=err,
        )

    try:
        conn = get_connection()
        try:
            columns, rows = execute_select(conn, sql)
            return QueryExecutionResult(
                ok=True,
                columns=columns,
                rows=rows,
            )
        except sqlite3.OperationalError as e:
            err_msg = str(e)
            if preset_id == "sales_by_category" and _is_json_sqlite_error(err_msg):
                try:
                    columns, rows = execute_category_sales_via_python()
                    return QueryExecutionResult(
                        ok=True,
                        columns=columns,
                        rows=rows,
                    )
                except Exception as e2:
                    return QueryExecutionResult(
                        ok=False,
                        columns=[],
                        rows=[],
                        execution_error=f"{err_msg}\n（Python 解析回退失败：{e2}）",
                    )
            return QueryExecutionResult(
                ok=False,
                columns=[],
                rows=[],
                execution_error=err_msg,
            )
        finally:
            conn.close()
    except Exception as e:
        return QueryExecutionResult(
            ok=False,
            columns=[],
            rows=[],
            execution_error=str(e),
        )
