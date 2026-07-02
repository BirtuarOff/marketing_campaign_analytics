"""Interactive dashboard generation.

Builds a self-contained HTML dashboard (Plotly) from the KPI query results.
The output file opens in any browser with no server required, and individual
figures are also exported to ``reports/figures`` for use in the README.
"""

from __future__ import annotations

from pathlib import Path
from typing import Dict

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from src.logger import get_logger
from src.utils import ensure_dir, format_currency, timeit

logger = get_logger(__name__)

TEMPLATE = "plotly_white"
PRIMARY = "#2563eb"
ACCENT = "#f59e0b"
PALETTE = ["#2563eb", "#0ea5e9", "#10b981", "#f59e0b", "#ef4444", "#8b5cf6"]


def _fig_campaign(df: pd.DataFrame) -> go.Figure:
    """Bar chart of acceptance rate per campaign."""
    fig = px.bar(
        df,
        x="campaign",
        y="acceptance_rate_pct",
        text="acceptance_rate_pct",
        color_discrete_sequence=[PRIMARY],
        title="Campaign Acceptance Rate (%)",
    )
    fig.update_traces(texttemplate="%{text:.1f}%", textposition="outside")
    fig.update_layout(template=TEMPLATE, yaxis_title="Acceptance rate (%)", xaxis_title="")
    return fig


def _fig_channels(df: pd.DataFrame) -> go.Figure:
    """Donut chart of purchase share by sales channel."""
    fig = px.pie(
        df,
        names="channel",
        values="total_purchases",
        hole=0.5,
        color_discrete_sequence=PALETTE,
        title="Purchase Share by Channel",
    )
    fig.update_layout(template=TEMPLATE)
    return fig


def _fig_products(df: pd.DataFrame) -> go.Figure:
    """Horizontal bar chart of revenue by product category."""
    fig = px.bar(
        df.sort_values("revenue"),
        x="revenue",
        y="category",
        orientation="h",
        text="revenue",
        color_discrete_sequence=[ACCENT],
        title="Revenue by Product Category",
    )
    fig.update_traces(texttemplate="$%{text:,.0f}", textposition="outside")
    fig.update_layout(template=TEMPLATE, xaxis_title="Revenue ($)", yaxis_title="")
    return fig


def _fig_segments(df: pd.DataFrame) -> go.Figure:
    """Combo chart: revenue and response rate by RFM segment."""
    fig = go.Figure()
    fig.add_bar(
        x=df["segment"],
        y=df["total_revenue"],
        name="Total revenue ($)",
        marker_color=PRIMARY,
    )
    fig.add_scatter(
        x=df["segment"],
        y=df["response_rate_pct"],
        name="Response rate (%)",
        yaxis="y2",
        mode="lines+markers",
        marker_color=ACCENT,
    )
    fig.update_layout(
        template=TEMPLATE,
        title="RFM Segments: Revenue vs. Campaign Response",
        yaxis=dict(title="Total revenue ($)"),
        yaxis2=dict(title="Response rate (%)", overlaying="y", side="right"),
        legend=dict(orientation="h", y=1.12),
    )
    return fig


def _fig_income(df: pd.DataFrame) -> go.Figure:
    """Grouped bars: spend and deal usage by income segment."""
    fig = go.Figure()
    fig.add_bar(x=df["income_segment"], y=df["avg_spend"], name="Avg spend ($)", marker_color=PRIMARY)
    fig.add_bar(
        x=df["income_segment"],
        y=df["avg_deal_purchases"] * 100,
        name="Avg deal purchases (x100)",
        marker_color=ACCENT,
    )
    fig.update_layout(
        template=TEMPLATE,
        barmode="group",
        title="Income Segments: Spend vs. Discount Sensitivity",
        yaxis_title="Value",
        legend=dict(orientation="h", y=1.12),
    )
    return fig


def _fig_age(df: pd.DataFrame) -> go.Figure:
    """Line chart of web vs store purchases across age groups."""
    fig = go.Figure()
    fig.add_scatter(
        x=df["age_group"], y=df["avg_web_purchases"], mode="lines+markers",
        name="Web purchases", marker_color=PRIMARY,
    )
    fig.add_scatter(
        x=df["age_group"], y=df["avg_store_purchases"], mode="lines+markers",
        name="Store purchases", marker_color=ACCENT,
    )
    fig.update_layout(
        template=TEMPLATE,
        title="Channel Preference by Age Group",
        yaxis_title="Avg purchases per customer",
        xaxis_title="Age group",
        legend=dict(orientation="h", y=1.12),
    )
    return fig


def _kpi_cards_html(overall: pd.Series) -> str:
    """Render headline KPIs as HTML metric cards."""
    cards = [
        ("Customers", f"{int(overall['total_customers']):,}"),
        ("Total Revenue", format_currency(float(overall["total_revenue"]))),
        ("Avg Revenue / Customer", format_currency(float(overall["avg_revenue_per_customer"]))),
        ("Avg Order Value", format_currency(float(overall["avg_order_value"]))),
        ("Last Campaign Response", f"{overall['last_campaign_response_rate_pct']}%"),
        ("Any Campaign Acceptance", f"{overall['any_campaign_acceptance_pct']}%"),
    ]
    card_html = "".join(
        f'<div class="card"><div class="value">{value}</div>'
        f'<div class="label">{label}</div></div>'
        for label, value in cards
    )
    return f'<div class="cards">{card_html}</div>'


_PAGE_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Marketing Campaign Analytics Dashboard</title>
<style>
  body {{ font-family: -apple-system, Segoe UI, Roboto, sans-serif;
         margin: 0; background: #f1f5f9; color: #0f172a; }}
  header {{ background: #0f172a; color: #fff; padding: 24px 32px; }}
  header h1 {{ margin: 0; font-size: 22px; }}
  header p {{ margin: 4px 0 0; color: #94a3b8; font-size: 14px; }}
  .cards {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
            gap: 16px; padding: 24px 32px 8px; }}
  .card {{ background: #fff; border-radius: 12px; padding: 18px;
           box-shadow: 0 1px 3px rgba(15,23,42,.08); }}
  .card .value {{ font-size: 24px; font-weight: 700; color: #2563eb; }}
  .card .label {{ font-size: 13px; color: #64748b; margin-top: 4px; }}
  .grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(480px, 1fr));
           gap: 16px; padding: 16px 32px 32px; }}
  .panel {{ background: #fff; border-radius: 12px; padding: 8px;
            box-shadow: 0 1px 3px rgba(15,23,42,.08); }}
</style>
</head>
<body>
<header>
  <h1>Marketing Campaign Analytics Dashboard</h1>
  <p>Customer, campaign, channel and segment performance &mdash; generated by the Python/SQL pipeline</p>
</header>
{kpi_cards}
<div class="grid">
{panels}
</div>
</body>
</html>
"""


@timeit
def build_dashboard(
    kpis: Dict[str, pd.DataFrame],
    dashboard_path: Path | str,
    figures_dir: Path | str,
) -> Path:
    """Build the self-contained HTML dashboard and export figures.

    Args:
        kpis: Named KPI DataFrames from :func:`src.kpis.compute_kpis`.
        dashboard_path: Destination HTML file.
        figures_dir: Directory for individual figure HTML exports.

    Returns:
        Path of the generated dashboard.
    """
    figures_dir = ensure_dir(figures_dir)
    dashboard_path = Path(dashboard_path)
    ensure_dir(dashboard_path.parent)

    figures = {
        "campaign_performance": _fig_campaign(kpis["campaign_performance"]),
        "channel_share": _fig_channels(kpis["channel_performance"]),
        "product_revenue": _fig_products(kpis["product_revenue"]),
        "rfm_segments": _fig_segments(kpis["rfm_segment_summary"]),
        "income_segments": _fig_income(kpis["income_segment_summary"]),
        "age_groups": _fig_age(kpis["age_group_summary"]),
    }

    panels: list[str] = []
    include_js = True  # embed plotly.js once, first panel only
    for name, fig in figures.items():
        fig.write_html(figures_dir / f"{name}.html", include_plotlyjs="cdn")
        panels.append(
            '<div class="panel">'
            + fig.to_html(full_html=False, include_plotlyjs=include_js)
            + "</div>"
        )
        include_js = False

    html = _PAGE_TEMPLATE.format(
        kpi_cards=_kpi_cards_html(kpis["overall_kpis"].iloc[0]),
        panels="\n".join(panels),
    )
    dashboard_path.write_text(html, encoding="utf-8")
    logger.info("Dashboard written to %s", dashboard_path)
    return dashboard_path
