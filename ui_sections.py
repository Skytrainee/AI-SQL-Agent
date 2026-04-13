"""
Streamlit 页面分段渲染：样式、输入区、Schema、SQL、解释、结果。

保持函数纯展示与少量 session_state 读写分离，便于替换为其他前端。
"""
from __future__ import annotations

import os
from typing import Any

import streamlit as st

from schema_service import SchemaSnapshot

# 首页示例问题（与 ecommerce.sqlite.sql 中种子数据一致：订单 created_at 均为 2025 年）
EXAMPLE_QUESTIONS: list[tuple[str, str]] = [
    ("查询2025年每个月的销售额", "查询2025年每个月的销售额"),
    ("找出消费金额最高的前10位用户", "找出消费金额最高的前10位用户"),
    ("按商品类目汇总订单中的销售件数", "按商品类目汇总订单中的销售件数"),
]


def inject_global_style() -> None:
    """简洁、偏商务演示的全局样式（字体、间距、区块标题）。"""
    st.markdown(
        """
<style>
  html, body, [class*="css"] {
    font-family: ui-sans-serif, system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
  }
  .asst-hero-title {
    font-size: 1.85rem;
    font-weight: 700;
    letter-spacing: -0.02em;
    color: #0f172a;
    margin-bottom: 0.35rem;
  }
  .asst-hero-sub {
    font-size: 1rem;
    color: #64748b;
    line-height: 1.55;
    margin-bottom: 0.25rem;
  }
  .asst-badge {
    display: inline-block;
    font-size: 0.72rem;
    font-weight: 600;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    color: #0369a1;
    background: #e0f2fe;
    padding: 0.2rem 0.55rem;
    border-radius: 999px;
    margin-bottom: 0.75rem;
  }
  .asst-section-label {
    font-size: 0.78rem;
    font-weight: 700;
    letter-spacing: 0.12em;
    text-transform: uppercase;
    color: #94a3b8;
    margin: 0 0 0.5rem 0;
  }
  .asst-card {
    border: 1px solid #e2e8f0;
    border-radius: 12px;
    padding: 1rem 1.15rem;
    background: #ffffff;
    box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04);
  }
  .asst-muted {
    color: #94a3b8;
    font-size: 0.9rem;
  }
  div[data-testid="stHorizontalBlock"] button {
    border-radius: 8px !important;
  }
</style>
        """,
        unsafe_allow_html=True,
    )


def render_mode_banner(*, use_llm: bool) -> None:
    """
    顶部模式说明：无 Key 时明确为离线演示，避免观众误以为调用了云端大模型。
    """
    if use_llm:
        st.success(
            "当前运行模式：**大模型 API**。已检测到 `OPENAI_API_KEY`，生成 SQL 将调用远程/兼容接口。"
        )
    else:
        st.info(
            "当前运行模式：**离线演示（零 API Key）**。未检测到 `OPENAI_API_KEY`，"
            "系统使用内置规则匹配常见问题并返回预设 SQL，完整链路（Schema 读取 → SQL → 执行 → 表格）均可展示。"
            "设置 Key 后将自动切换为真实大模型；也可设置 `AI_SQL_DEMO_MODE=1` 在有 Key 时仍强制离线演示。"
        )


def render_hero() -> None:
    """页头：标题与项目简介。"""
    st.markdown('<p class="asst-badge">Demo · Natural Language to SQL</p>', unsafe_allow_html=True)
    st.markdown(
        '<p class="asst-hero-title">基于 LLM 的 SQL 生成系统（AI SQL Agent）</p>',
        unsafe_allow_html=True,
    )
    st.markdown(
        '<p class="asst-hero-sub">输入自然语言问题 → 自动结合真实库表结构生成 <strong>SQLite SELECT</strong> '
        "→ 展示 SQL、解释与查询结果。适用于数据分析原型与能力演示。</p>",
        unsafe_allow_html=True,
    )


def init_session_state() -> None:
    """初始化与输入框绑定的 session 键。"""
    if "nl_query" not in st.session_state:
        st.session_state.nl_query = ""
    if "last_bundle" not in st.session_state:
        st.session_state.last_bundle = None
    if "last_exec" not in st.session_state:
        st.session_state.last_exec = None
    if "last_question" not in st.session_state:
        st.session_state.last_question = ""
    if "last_risk_notes" not in st.session_state:
        st.session_state.last_risk_notes = []


def render_sidebar_settings(*, use_llm: bool) -> str:
    """
    侧边栏：数据文件说明 + 模型配置。
    返回模型覆盖字符串（可能为空）。
    """
    st.sidebar.markdown('<p class="asst-section-label">设置</p>', unsafe_allow_html=True)
    st.sidebar.caption("数据文件位于项目根目录：`ecommerce.db`（Schema 始终从本地实时读取）")
    st.sidebar.divider()
    if use_llm:
        st.sidebar.caption("模式：**API 生成 SQL**")
    else:
        st.sidebar.caption("模式：**离线演示**（内置 SQL 模板）")
    model_override = st.sidebar.text_input(
        "模型名称（仅 API 模式生效）",
        value=os.getenv("LLM_MODEL", "") or "",
        placeholder="默认 gpt-4o-mini",
        help="离线演示下忽略此项；配置 OPENAI_API_KEY 后用于指定模型。",
        disabled=not use_llm,
    )
    if use_llm:
        st.sidebar.caption("需配置 `OPENAI_API_KEY`；兼容网关可设 `OPENAI_BASE_URL`。")
    else:
        st.sidebar.caption("无需 Key 即可演示。若已配置 Key 仍想离线展示，可设环境变量 `AI_SQL_DEMO_MODE=1`。")
    return model_override if use_llm else ""


def render_example_question_buttons() -> None:
    """三个示例问题按钮：点击后写入输入框并刷新页面。"""
    st.markdown('<p class="asst-section-label">快速示例</p>', unsafe_allow_html=True)
    cols = st.columns(3)
    for i, (label, text) in enumerate(EXAMPLE_QUESTIONS):
        with cols[i]:
            if st.button(label, key=f"example_{i}", use_container_width=True):
                st.session_state.nl_query = text
                st.rerun()


def render_natural_language_input() -> None:
    """自然语言输入区（与 session_state.nl_query 绑定）。"""
    st.markdown('<p class="asst-section-label">问题描述</p>', unsafe_allow_html=True)
    st.text_area(
        "自然语言问题",
        height=150,
        key="nl_query",
        label_visibility="collapsed",
        placeholder="例如：查询 2025 年每个月的订单销售额（与演示库订单日期一致）。",
    )


def render_run_button() -> bool:
    """主操作按钮。"""
    return st.button("生成并执行 SQL", type="primary", use_container_width=False)


def render_schema_panel(snapshot: SchemaSnapshot) -> None:
    """数据库 Schema 展示区（主区域右侧或独立卡片）。"""
    st.markdown('<p class="asst-section-label">数据库 Schema</p>', unsafe_allow_html=True)
    if not snapshot.sections:
        st.warning("未检测到用户表。")
        return

    st.markdown('<div class="asst-card">', unsafe_allow_html=True)
    for table_name, cols in snapshot.sections:
        with st.expander(f"**{table_name}** · {len(cols)} 列", expanded=False):
            lines = []
            for c in cols:
                flags = []
                if c["pk"]:
                    flags.append("PK")
                if c["notnull"]:
                    flags.append("NOT NULL")
                flag_s = f" · {' / '.join(flags)}" if flags else ""
                lines.append(f"`{c['name']}` · {c['type'] or 'ANY'}{flag_s}")
            st.markdown("\n\n".join(lines))
    st.markdown("</div>", unsafe_allow_html=True)


def render_sql_section(bundle: dict[str, Any] | None) -> None:
    """生成 SQL 与涉及表展示。"""
    st.markdown("---")
    st.markdown('<p class="asst-section-label">生成 SQL</p>', unsafe_allow_html=True)
    if not bundle:
        st.markdown('<p class="asst-muted">执行查询后，将在此展示模型生成的 SQL 与引用表。</p>', unsafe_allow_html=True)
        return

    tables = bundle.get("tables") or []
    if tables:
        st.caption("涉及表：" + " · ".join(f"`{t}`" for t in tables))
    if bundle.get("source") == "offline_preset":
        st.caption("生成方式：**离线预设规则**（未调用大模型）")

    sql = bundle.get("sql") or ""
    st.markdown('<div class="asst-card">', unsafe_allow_html=True)
    st.code(sql or "-- （空）", language="sql")
    st.markdown("</div>", unsafe_allow_html=True)


def render_explanation_section(bundle: dict[str, Any] | None) -> None:
    """自然语言解释说明。"""
    st.markdown('<p class="asst-section-label">SQL 解释说明</p>', unsafe_allow_html=True)
    if not bundle:
        st.markdown('<p class="asst-muted">生成完成后，这里会展示模型对查询逻辑与口径的说明。</p>', unsafe_allow_html=True)
        return

    exp = bundle.get("explanation") or "（无）"
    st.markdown('<div class="asst-card">', unsafe_allow_html=True)
    st.markdown(exp)
    st.markdown("</div>", unsafe_allow_html=True)


def render_risk_notes(notes: list[str]) -> None:
    """预留：SQL 风险检测结果（hooks.detect_sql_risks）。"""
    if not notes:
        return
    for n in notes:
        st.warning(n)


def render_result_section(exec_result: Any | None, bundle: dict[str, Any] | None) -> None:
    """查询结果表格或错误信息。"""
    st.markdown('<p class="asst-section-label">查询结果</p>', unsafe_allow_html=True)

    if exec_result is None:
        st.markdown('<p class="asst-muted">尚无执行结果。点击「生成并执行 SQL」后在此展示表格或错误信息。</p>', unsafe_allow_html=True)
        return

    if exec_result.validation_error:
        st.error(f"安全校验未通过：{exec_result.validation_error}")
        return

    if exec_result.execution_error:
        st.error(f"执行 SQL 失败：{exec_result.execution_error}")
        return

    if not exec_result.ok:
        st.error("未知执行错误。")
        return

    columns = exec_result.columns
    rows = exec_result.rows
    if not rows:
        st.warning("未查询到结果。")
        return

    display_data = [dict(zip(columns, row)) for row in rows]
    st.markdown('<div class="asst-card">', unsafe_allow_html=True)
    st.dataframe(display_data, use_container_width=True, hide_index=True)
    st.caption(f"共 {len(rows)} 行 · {len(columns)} 列")
    st.markdown("</div>", unsafe_allow_html=True)

    _ = bundle  # 预留：结果总结可结合原问题与 bundle


def render_input_column() -> bool:
    """
    左栏：输入区 + 示例 + 按钮。
    返回是否点击了「生成并执行」。
    """
    st.markdown('<p class="asst-section-label">输入区</p>', unsafe_allow_html=True)
    st.markdown('<div class="asst-card">', unsafe_allow_html=True)
    render_example_question_buttons()
    render_natural_language_input()
    clicked = render_run_button()
    st.markdown("</div>", unsafe_allow_html=True)
    return clicked
