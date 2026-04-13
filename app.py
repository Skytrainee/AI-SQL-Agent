"""
基于 LLM 的 SQL 生成与执行 Demo（Streamlit）— 展示向布局与模块化逻辑。

运行：streamlit run app.py
"""
from __future__ import annotations

from typing import Any

import streamlit as st

from hooks import detect_sql_risks
from llm_client import generate_sql_bundle
from runtime_config import use_real_llm
from schema_service import load_schema_snapshot
from sql_runner import QueryExecutionResult, execute_user_sql
from ui_sections import (
    init_session_state,
    inject_global_style,
    render_explanation_section,
    render_hero,
    render_input_column,
    render_mode_banner,
    render_result_section,
    render_risk_notes,
    render_schema_panel,
    render_sidebar_settings,
    render_sql_section,
)


def run_generation_pipeline(
    schema_text: str,
    question: str,
    model_override: str,
) -> tuple[dict[str, Any] | None, QueryExecutionResult | None, list[str], str | None]:
    """
    编排：调用模型 →（预留）风险检测 → 执行 SQL。
    返回 (bundle, exec_result, risk_notes, error_message)。
    error_message 非空表示流程在模型或解析阶段失败。
    """
    try:
        bundle = generate_sql_bundle(schema_text, question, model=model_override or None)
    except ValueError as e:
        return None, None, [], str(e)
    except Exception as e:
        return None, None, [], f"调用模型失败：{e}"

    sql = bundle.get("sql", "")
    risks = detect_sql_risks(sql, schema_text)
    preset_id = bundle.get("preset_id")
    preset_id_str = str(preset_id) if preset_id is not None else None
    exec_result = execute_user_sql(sql, preset_id=preset_id_str)
    return bundle, exec_result, risks, None


def render_output_panels() -> None:
    """根据最近一次成功的 session 状态，渲染 SQL / 解释 / 结果。"""
    bundle = st.session_state.get("last_bundle")
    exec_result = st.session_state.get("last_exec")
    render_sql_section(bundle)
    render_explanation_section(bundle)
    if st.session_state.get("last_risk_notes"):
        render_risk_notes(st.session_state.last_risk_notes)
    render_result_section(exec_result, bundle)


def main() -> None:
    st.set_page_config(
        page_title="AI SQL Agent",
        page_icon="📊",
        layout="wide",
        initial_sidebar_state="collapsed",
    )
    inject_global_style()
    init_session_state()
    render_hero()
    llm_on = use_real_llm()
    render_mode_banner(use_llm=llm_on)

    model_override = render_sidebar_settings(use_llm=llm_on)

    try:
        snapshot = load_schema_snapshot()
    except FileNotFoundError as e:
        st.error(str(e))
        st.stop()

    # schema 变更时刷新 LLM 用的文本缓存
    if (
        "schema_text" not in st.session_state
        or st.session_state.get("_schema_key") != snapshot.schema_text
    ):
        st.session_state.schema_text = snapshot.schema_text
        st.session_state._schema_key = snapshot.schema_text

    left, right = st.columns([1.05, 1.0], gap="large")

    with left:
        run_clicked = render_input_column()

    with right:
        render_schema_panel(snapshot)

    if run_clicked:
        q = (st.session_state.get("nl_query") or "").strip()
        if not q:
            st.warning("请先输入自然语言问题，或点击上方示例。")
        else:
            spin_msg = (
                "离线演示：匹配预设 SQL 并执行查询…"
                if not use_real_llm()
                else "正在调用大模型生成 SQL 并执行查询…"
            )
            with st.spinner(spin_msg):
                bundle, exec_result, risks, err = run_generation_pipeline(
                    st.session_state.schema_text,
                    q,
                    model_override,
                )
            if err:
                st.error(err)
            else:
                st.session_state.last_bundle = bundle
                st.session_state.last_exec = exec_result
                st.session_state.last_question = q
                st.session_state.last_risk_notes = risks

    render_output_panels()


if __name__ == "__main__":
    main()
