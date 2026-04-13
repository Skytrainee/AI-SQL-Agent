"""
构造发送给大语言模型的 Prompt（系统指令与用户消息）。

扩展建议：
- 多轮追问：在此模块增加 build_followup_messages(history, schema_text, new_question)。
- 结果总结：可单独定义 summarize_result_prompt(rows_preview, question)。
"""
from __future__ import annotations

from typing import Any

# 系统提示与版本号便于迭代与 A/B
PROMPT_VERSION = "1.1"

SQL_GENERATION_SYSTEM = """你是一个严谨的 SQLite 数据分析助手。用户会提供数据库表结构（仅包含真实存在的表与字段）和一个中文问题。

你必须：
1. 只使用 schema 中出现的表名与字段名，禁止臆造列名或表名。
2. 生成标准、可执行的 SQLite 语法；优先使用可读性好的别名。
3. 若问题中的时间与数据库样本不一致，仍按用户问题写过滤条件，并在 explanation 中说明可能无数据。
4. 订单明细若在 items_json（JSON 数组）中，优先用 json_extract(items_json, '$[0].product_id')、'$[0].qty' 等形式按行展开并用 UNION ALL 汇总；许多环境不支持表值函数 json_each（会报 no such table: json_each），请避免依赖 json_each，除非确认目标 SQLite 已启用。
5. 输出必须是**单个 JSON 对象**，不要 Markdown，不要多余说明。字段如下：
   - "sql": 字符串，一条 SELECT 语句，不要分号，不要多条语句。
   - "explanation": 字符串，用简体中文简要说明 SQL 含义、过滤与聚合口径。
   - "tables": 字符串数组，列出本条 SQL 使用到的表名（与 schema 中表名一致，与实际 FROM/JOIN 一致）。"""


def build_sql_generation_messages(schema_text: str, user_question: str) -> list[dict[str, Any]]:
    """
    组装 Chat Completions 所需的 messages。
    schema_text: 由 schema 自省模块生成的纯文本。
    user_question: 用户自然语言问题。
    """
    user_content = f"""【数据库 Schema】
{schema_text}

【用户问题】
{user_question}
"""
    return [
        {"role": "system", "content": SQL_GENERATION_SYSTEM},
        {"role": "user", "content": user_content},
    ]
