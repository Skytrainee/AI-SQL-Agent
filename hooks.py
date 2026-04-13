"""
预留扩展钩子：SQL 风险检测、多轮上下文、结果总结等。

当前返回空/占位，便于后续在不改动主流程的情况下接入逻辑。
"""
from __future__ import annotations

from typing import Any


def detect_sql_risks(sql: str, schema_text: str) -> list[str]:
    """
    预留：返回风险/警告文案列表（如疑似全表扫描、未限定时间范围等）。
    接入时可在 app 中于「执行 SQL」前展示为 st.warning。
    """
    _ = (sql, schema_text)
    return []


def build_conversation_context() -> list[dict[str, str]]:
    """
    预留：多轮追问时维护 message 历史。
    返回 OpenAI 风格的 role/content 列表片段，可拼入 prompts。
    """
    return []


def summarize_query_result(
    *,
    question: str,
    columns: list[str],
    rows: list[tuple[Any, ...]],
    max_rows_sample: int = 5,
) -> str | None:
    """
    预留：对查询结果做一句话/短段落总结；未实现时返回 None。
    接入时可调用 LLM 或规则引擎。
    """
    _ = (question, columns, rows, max_rows_sample)
    return None
