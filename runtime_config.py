"""
运行模式：是否调用真实大模型 API。

规则：
- 未设置 OPENAI_API_KEY（或为空）→ 自动进入离线演示模式（预设 SQL，无需联网调模型）。
- 设置 AI_SQL_DEMO_MODE=1/true → 即使用户配置了 Key，也强制离线演示（便于对照展示）。
- 配置 Key 且未强制演示 → 走 OpenAI 兼容接口（与 llm_client 一致）。

扩展：后续可在此增加「本地 Ollama」「Groq」等开关。
"""
from __future__ import annotations

import os


def _truthy(val: str) -> bool:
    return val.strip().lower() in ("1", "true", "yes", "on")


def force_offline_demo() -> bool:
    """环境变量强制仅演示（不请求大模型）。"""
    return _truthy(os.getenv("AI_SQL_DEMO_MODE", ""))


def has_openai_key() -> bool:
    return bool(os.getenv("OPENAI_API_KEY", "").strip())


def use_real_llm() -> bool:
    """为 True 时调用远程/本地 LLM；为 False 时使用离线预设逻辑。"""
    if force_offline_demo():
        return False
    return has_openai_key()


def mode_label() -> str:
    if use_real_llm():
        return "大模型 API 模式"
    return "离线演示模式（无 API Key）"
