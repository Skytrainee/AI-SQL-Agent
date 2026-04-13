"""
大语言模型调用与结构化结果解析。

扩展建议：
- 切换供应商：封装统一的 chat_completion 接口，内部按配置路由。
- 流式输出：将 call_chat_completion 改为 stream 并在 UI 中增量展示。
"""
from __future__ import annotations

import json
import os
import re
from typing import Any

from openai import OpenAI

from offline_demo import match_offline_bundle
from prompts import build_sql_generation_messages
from runtime_config import use_real_llm


def strip_code_fence(text: str) -> str:
    """若模型用 ```json ... ``` 包裹，去掉围栏。"""
    t = text.strip()
    m = re.match(r"^```(?:json)?\s*([\s\S]*?)\s*```$", t, re.IGNORECASE)
    if m:
        return m.group(1).strip()
    return t


def parse_generation_json(content: str) -> dict[str, Any]:
    """从模型原始文本中解析 JSON 对象。"""
    raw = strip_code_fence(content)
    return json.loads(raw)


def normalize_sql_bundle(data: dict[str, Any]) -> dict[str, Any]:
    """校验必填字段并规范化类型。"""
    for key in ("sql", "explanation", "tables"):
        if key not in data:
            raise ValueError(f"模型 JSON 缺少字段: {key}")

    if not isinstance(data["tables"], list):
        data["tables"] = [str(data["tables"])]
    data["tables"] = [str(x) for x in data["tables"]]
    data["sql"] = str(data["sql"]).strip()
    data["explanation"] = str(data["explanation"]).strip()
    return data


def get_openai_client() -> OpenAI:
    """根据环境变量创建客户端。"""
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if not api_key:
        raise ValueError(
            "未设置环境变量 OPENAI_API_KEY。请在系统环境或 .env 中配置 API Key。"
        )
    base_url = os.getenv("OPENAI_BASE_URL", "").strip() or None
    return OpenAI(api_key=api_key, base_url=base_url)


def resolve_model_name(model_override: str | None) -> str:
    """解析最终模型名：页面覆盖 > 环境变量 > 默认。"""
    if model_override and model_override.strip():
        return model_override.strip()
    return os.getenv("LLM_MODEL", "").strip() or "gpt-4o-mini"


def call_chat_completion(messages: list[dict[str, Any]], model: str) -> str:
    """
    调用 Chat Completions，返回 assistant 文本内容。
    """
    client = get_openai_client()
    resp = client.chat.completions.create(
        model=model,
        temperature=0.1,
        messages=messages,
    )
    return (resp.choices[0].message.content or "").strip()


def generate_sql_bundle(
    schema_text: str,
    user_question: str,
    *,
    model: str | None = None,
) -> dict[str, Any]:
    """
    完整流程：
    - 无 API Key（或未强制演示但无 Key）：离线预设匹配，不请求网络。
    - 否则：构造 prompt → 调用模型 → 解析 JSON → 规范化。

    返回 dict 至少含: sql, explanation, tables；离线时额外含 source、preset_id。
    """
    if not use_real_llm():
        _ = schema_text, model  # 预留：未来可按 schema 校验预设
        return match_offline_bundle(user_question)

    messages = build_sql_generation_messages(schema_text, user_question)
    model_name = resolve_model_name(model)
    content = call_chat_completion(messages, model_name)
    try:
        data = parse_generation_json(content)
    except json.JSONDecodeError as e:
        raise ValueError(f"模型返回不是合法 JSON: {e}\n原始输出:\n{content[:2000]}") from e
    out = normalize_sql_bundle(data)
    out["source"] = "llm"
    return out
