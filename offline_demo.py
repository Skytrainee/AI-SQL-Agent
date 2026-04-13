"""
离线演示：将自然语言映射到预设 SQL，不调用任何大模型接口。

与 ui_sections.EXAMPLE_QUESTIONS 中的示例保持语义一致，便于零 Key 演示完整链路。
"""
from __future__ import annotations

import re
from typing import Any


def _bundle(sql: str, explanation: str, tables: list[str], preset_id: str) -> dict[str, Any]:
    return {
        "sql": sql.strip(),
        "explanation": explanation.strip(),
        "tables": tables,
        "source": "offline_preset",
        "preset_id": preset_id,
    }


def _sql_sales_monthly_for_year(year: str) -> str:
    """按指定年份汇总每月销售额（year 须为 4 位数字，与种子数据一致）。"""
    if not (year.isdigit() and len(year) == 4):
        year = "2025"
    return f"""
SELECT strftime('%Y-%m', created_at) AS month,
       SUM(total_amount) AS sales_amount
FROM orders
WHERE strftime('%Y', created_at) = '{year}'
  AND status NOT IN ('cancelled')
GROUP BY 1
ORDER BY 1
""".strip()

# 消费金额 Top10 用户
SQL_TOP10_USERS = """
SELECT u.id AS user_id,
       COALESCE(u.nickname, u.username) AS display_name,
       SUM(o.total_amount) AS total_spend
FROM orders o
JOIN users u ON u.id = o.user_id
WHERE o.status NOT IN ('cancelled')
GROUP BY u.id, display_name
ORDER BY total_spend DESC
LIMIT 10
""".strip()

def _build_sales_by_category_sql(max_line_items: int = 8) -> str:
    """
    按类目汇总订单行销量。

    不使用 json_each 表值函数：Windows 自带 Python 等环境下的 sqlite3 常未启用/未注册
    json_each，会报「no such table: json_each」。改用 json_extract 按数组下标展开，仅依赖 JSON1 标量函数。
    """
    chunks: list[str] = []
    for i in range(max_line_items):
        chunks.append(
            f"""
  SELECT p.category AS product_category,
         CAST(json_extract(o.items_json, '$[{i}].qty') AS INTEGER) AS line_qty
  FROM orders o
  JOIN products p ON p.id = CAST(json_extract(o.items_json, '$[{i}].product_id') AS INTEGER)
  WHERE o.status NOT IN ('cancelled')
    AND json_extract(o.items_json, '$[{i}].product_id') IS NOT NULL
""".strip()
        )
    union_body = "\n\n  UNION ALL\n\n".join(chunks)
    return f"""
SELECT t.product_category,
       SUM(t.line_qty) AS total_qty_sold
FROM (
{union_body}
) AS t
GROUP BY t.product_category
ORDER BY total_qty_sold DESC
""".strip()


SQL_SALES_BY_CATEGORY = _build_sales_by_category_sql(8)

SQL_FALLBACK = """
SELECT COUNT(*) AS user_count FROM users
""".strip()


def _norm(q: str) -> str:
    return re.sub(r"\s+", "", q.strip())


def match_offline_bundle(user_question: str) -> dict[str, Any]:
    """
    根据问题返回预设 bundle；无法匹配时返回通用兜底查询。
    """
    raw = user_question.strip()
    n = _norm(raw)

    # 示例 1：按年分月销售额（种子订单均为 2025-03，示例按钮使用 2025）
    if "月" in raw and ("销售" in raw or "销售额" in raw or "营业额" in raw):
        if "2024" in raw:
            y = "2024"
        elif "2025" in raw:
            y = "2025"
        else:
            y = "2025"
        note = (
            f"按 orders.created_at 所在月份聚合 total_amount，排除 cancelled。"
            f"当前演示库订单集中在 {y} 年；若该年无数据则结果为空。"
        )
        return _bundle(
            _sql_sales_monthly_for_year(y),
            note,
            ["orders"],
            f"sales_{y}_monthly",
        )

    # 示例 2：消费 Top10 用户
    if ("用户" in raw or "顾客" in raw or "买家" in raw) and (
        "10" in n or "十" in raw or "top" in raw.lower()
    ):
        if any(k in raw for k in ("消费", "购买", "金额", "花费", "支付", "订单")):
            return _bundle(
                SQL_TOP10_USERS,
                "按用户汇总非取消订单的 total_amount，降序取前 10；"
                "展示 user_id、昵称/用户名与总消费。",
                ["orders", "users"],
                "top10_users_spend",
            )

    # 示例 3：按类目汇总订单行销量（依赖 items_json 中 product_id、qty）
    has_category_intent = any(
        k in raw for k in ("类目", "类别", "品类", "分类")
    ) or ("类" in raw and "商品" in raw)
    has_qty_intent = any(
        k in raw for k in ("销量", "销售数量", "售出", "件数", "销售件数", "数量")
    )
    if has_category_intent and has_qty_intent:
        return _bundle(
            SQL_SALES_BY_CATEGORY,
            "用 json_extract(items_json, '$[下标].product_id/qty') 展开订单行（避免 json_each 在部分环境不可用），"
            "关联 products.category 分组求和；排除已取消订单。",
            ["orders", "products"],
            "sales_by_category",
        )

    # 兜底：仍可展示「生成 SQL → 执行 → 表格」闭环
    return _bundle(
        SQL_FALLBACK,
        "【离线演示】未匹配到内置的 3 条示例语义。当前返回用户表行数作为占位查询。"
        "配置环境变量 OPENAI_API_KEY 后，将由大模型根据完整 Schema 自动生成 SQL。",
        ["users"],
        "fallback_user_count",
    )
