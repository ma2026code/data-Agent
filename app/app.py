# -*- coding: utf-8 -*-
"""经营数据分析服务：用 Python(pandas) 完成指标计算与维度拆解。
n8n 的 AI Agent 通过 HTTP 调用本服务，不需要让模型直接写代码执行。
"""
import pandas as pd
from fastapi import FastAPI, Request
from pydantic import BaseModel
from typing import Dict, Optional

DATA_PATH = "/data/orders.csv"

app = FastAPI(title="经营数据分析服务（Python/pandas）")

COLUMN_MAP = {
    "region": "地区",
    "channel": "渠道",
    "category": "品类",
    "month": "月份",
    "date": "订单日期",
}


def load():
    df = pd.read_csv(DATA_PATH, encoding="utf-8-sig", parse_dates=["订单日期"])
    df["月份"] = df["订单日期"].dt.strftime("%Y-%m")
    return df


class AnalyzeRequest(BaseModel):
    metric: str = "sales"          # sales / margin / refund_rate / orders
    group_by: str = "region"       # region / channel / category / month
    region: Optional[str] = None   # 华东 / 华北 / 华南 / 西南 / 东北
    channel: Optional[str] = None  # 线上 / 线下 / 分销
    category: Optional[str] = None # 数码 / 服饰 / 食品 / 家居 / 美妆
    month: Optional[str] = None    # 例如 2025-07
    date: Optional[str] = None     # 例如 2025-07-01
    filters: Optional[Dict[str, str]] = None  # 兼容旧格式 {"region": "华东"}
    top_n: int = 10


@app.get("/health")
def health():
    return {"status": "ok", "service": "analyst"}


@app.post("/analyze")
def analyze(req: AnalyzeRequest):
    df = load()
    filters = dict(req.filters or {})
    for key in ("region", "channel", "category", "month", "date"):
        val = getattr(req, key)
        if val:
            filters[key] = val
    for key, val in filters.items():
        col = COLUMN_MAP.get(key, key)
        if col in df.columns:
            df = df[df[col] == val]
    if df.empty:
        return {"rows": [], "summary": None, "note": "no data for filters"}

    group_col = COLUMN_MAP.get(req.group_by, req.group_by)
    if group_col not in df.columns:
        group_col = "地区"
    agg = (
        df.groupby(group_col)
        .agg(
            orders=("订单ID", "count"),
            sales=("销售额", "sum"),
            cost=("成本", "sum"),
            refunds=("是否退货", "sum"),
        )
        .reset_index()
    )
    agg["margin"] = (agg["sales"] - agg["cost"]) / agg["sales"]
    agg["refund_rate"] = agg["refunds"] / agg["orders"]
    agg["sales"] = agg["sales"].round(2)
    agg["cost"] = agg["cost"].round(2)
    agg["margin"] = agg["margin"].round(4)
    agg["refund_rate"] = agg["refund_rate"].round(4)

    rows = agg.sort_values("sales", ascending=False).head(req.top_n).to_dict("records")
    total_sales = float(df["销售额"].sum())
    total_cost = float(df["成本"].sum())
    summary = {
        "orders": int(df.shape[0]),
        "sales": round(total_sales, 2),
        "margin": round((total_sales - total_cost) / total_sales, 4),
        "refund_rate": round(float(df["是否退货"].mean()), 4),
    }

    @app.post("/trend")
    async def get_trend(request: Request):
        """
        按月获取指标趋势，用于周报
        请求体示例：
        {
            "metric": "sales",          # sales / margin / refund_rate / orders
            "filters": {               # 可选
                "region": "华东",
                "channel": "线上"
            }
        }
        返回：各月的指标值，按月份排序
        """
        import pandas as pd
        from datetime import datetime

        # 读取 CSV
        df = pd.read_csv('orders.csv', encoding='utf-8-sig')

        # 解析请求
        body = await request.json()
        metric = body.get("metric", "sales")
        filters = body.get("filters", {})

        # 应用过滤器
        for key, value in filters.items():
            if key in df.columns and value:
                df = df[df[key] == value]

        # 确保订单日期是 datetime 类型
        df['订单日期'] = pd.to_datetime(df['订单日期'])

        # 提取月份（格式：2025-07）
        df['month'] = df['订单日期'].dt.strftime('%Y-%m')

        # 按月份分组
        grouped = df.groupby('month')

        # 根据指标计算
        result = []
        for month, group in grouped:
            total_sales = group['销售额'].sum()
            total_cost = group['成本'].sum()
            total_orders = group['订单ID'].nunique()
            refund_orders = group[group['是否退货'] == 1]['订单ID'].nunique()

            if metric == "sales":
                value = total_sales
            elif metric == "margin":
                value = (total_sales - total_cost) / total_sales * 100 if total_sales > 0 else 0
            elif metric == "refund_rate":
                value = refund_orders / total_orders * 100 if total_orders > 0 else 0
            elif metric == "orders":
                value = total_orders
            else:
                value = total_sales

            result.append({
                "month": month,
                "value": round(value, 1)
            })

        # 按月份排序
        result = sorted(result, key=lambda x: x['month'])

        return {
            "metric": metric,
            "filters": filters,
            "trend": result
        }
    return {"group_by": group_col, "rows": rows, "summary": summary}
