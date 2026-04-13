"""
读取并缓存数据库 Schema，供 LLM 与页面展示使用。

扩展建议：
- 增加视图、索引说明：扩展 build_schema_for_llm 输出内容。
- 按业务域过滤表：传入 allow_tables 减少 token。
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from db_utils import build_schema_for_llm, get_connection, get_schema_sections_for_ui


@dataclass(frozen=True)
class SchemaSnapshot:
    """某次连接自省得到的 schema 快照。"""

    schema_text: str
    sections: list[tuple[str, list[dict[str, Any]]]]


def load_schema_snapshot() -> SchemaSnapshot:
    """
    连接 ecommerce.db，读取全部用户表及字段，返回文本 + UI 分段数据。
    """
    conn = get_connection()
    try:
        text = build_schema_for_llm(conn)
        sections = get_schema_sections_for_ui(conn)
        return SchemaSnapshot(schema_text=text, sections=sections)
    finally:
        conn.close()
