"""
Supply Chain Intelligence Platform
One-page Streamlit dashboard powered by AI.
Run with:  streamlit run app.py
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
from dotenv import load_dotenv

from utils.excel_reader import read_excel, auto_select_sheet, map_columns
from utils.helpers import format_currency, risk_color
from services.prediction_engine import build_summary
from services.scoring_engine import calculate_score
from services.recommendation_engine import generate_recommendations
from services.ai_service import get_ai_recommendations, get_ai_chat_response, get_pandas_agent_response

load_dotenv()

# ─────────────────────────────────────────────────────────────────────────────
# Page config
# ─────────────────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Supply Chain Intelligence Platform",
    page_icon="📦",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ─────────────────────────────────────────────────────────────────────────────
# CSS Theme — modern blue / white / minimal
# ─────────────────────────────────────────────────────────────────────────────
st.markdown("""
<style>
html, body, [class*="css"] { font-family: 'Inter', sans-serif; }
.main { background: #F8FAFC; }

.header-banner {
    background: linear-gradient(135deg, #1E40AF 0%, #3B82F6 100%);
    border-radius: 12px; padding: 28px 36px;
    color: white; margin-bottom: 24px;
}
.header-banner h1 { margin: 0; font-size: 2rem; font-weight: 700; }
.header-banner p  { margin: 4px 0 0; opacity: 0.85; font-size: 1rem; }

.section-title {
    font-size: 1.15rem; font-weight: 700; color: #1E40AF;
    border-left: 4px solid #3B82F6; padding-left: 12px; margin: 28px 0 16px;
}

.metric-card {
    background: white; border-radius: 12px; padding: 20px 24px;
    box-shadow: 0 1px 4px rgba(0,0,0,0.08); border-top: 4px solid #3B82F6;
    text-align: center;
}
.metric-card .label { color:#64748B; font-size:0.8rem; font-weight:600; text-transform:uppercase; letter-spacing:0.05em; }
.metric-card .value { color:#1E293B; font-size:1.85rem; font-weight:800; margin:4px 0; }
.metric-card .sub   { color:#94A3B8; font-size:0.78rem; }

.ai-report {
    background: white; border-radius: 12px; padding: 24px 28px;
    box-shadow: 0 1px 4px rgba(0,0,0,0.08); border-left: 4px solid #8B5CF6;
}

div[data-testid="stDataFrame"] { border-radius: 8px; }
</style>
""", unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────────────────────────────────────

def metric_card(label: str, value: str, sub: str = "", border_color: str = "#3B82F6") -> str:
    return f"""
    <div class="metric-card" style="border-top-color:{border_color}">
        <div class="label">{label}</div>
        <div class="value">{value}</div>
        <div class="sub">{sub}</div>
    </div>"""


def risk_badge(risk: str) -> str:
    cls = {"HIGH": "badge-high", "MEDIUM": "badge-medium", "LOW": "badge-low"}.get(
        str(risk).upper(), "badge-low"
    )
    return f'<span class="{cls}">{risk}</span>'


def render_gauge(score: float, label: str, color: str) -> go.Figure:
    fig = go.Figure(go.Indicator(
        mode="gauge+number+delta",
        value=score,
        number={"suffix": "/100", "font": {"size": 36, "color": "#1E293B"}},
        title={"text": f"<b>{label}</b>", "font": {"size": 18, "color": color}},
        gauge={
            "axis":       {"range": [0, 100], "tickwidth": 1, "tickcolor": "#CBD5E1"},
            "bar":        {"color": color, "thickness": 0.25},
            "bgcolor":    "white",
            "borderwidth": 0,
            "steps": [
                {"range": [0, 40],   "color": "#FEE2E2"},
                {"range": [40, 60],  "color": "#FEF3C7"},
                {"range": [60, 80],  "color": "#DBEAFE"},
                {"range": [80, 100], "color": "#D1FAE5"},
            ],
            "threshold": {
                "line":  {"color": color, "width": 4},
                "thickness": 0.75,
                "value":     score,
            },
        },
    ))
    fig.update_layout(
        height=280, margin=dict(t=40, b=10, l=20, r=20),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
    )
    return fig


def render_component_bar(components: dict) -> go.Figure:
    names  = list(components.keys())
    scores = [v[0] for v in components.values()]
    colors = ["#10B981" if s >= 70 else "#F59E0B" if s >= 40 else "#EF4444" for s in scores]

    fig = go.Figure(go.Bar(
        x=scores, y=names, orientation="h",
        marker_color=colors,
        text=[f"{s:.0f}" for s in scores],
        textposition="outside",
    ))
    fig.update_layout(
        height=250, margin=dict(t=10, b=10, l=10, r=40),
        xaxis=dict(range=[0, 110], showgrid=False, showticklabels=False),
        yaxis=dict(showgrid=False),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
    )
    return fig


# ─────────────────────────────────────────────────────────────────────────────
# Header
# ─────────────────────────────────────────────────────────────────────────────
st.markdown("""
<div class="header-banner">
    <h1>📦 Supply Chain Intelligence Platform</h1>
    <p>AI-powered demand forecasting · inventory risk analysis · strategic recommendations</p>
</div>
""", unsafe_allow_html=True)


# ═════════════════════════════════════════════════════════════════════════════
# SECTION 1 — UPLOAD
# ═════════════════════════════════════════════════════════════════════════════
st.markdown('<div class="section-title">① Upload Excel Data</div>', unsafe_allow_html=True)

uploaded = st.file_uploader(
    "Upload your supply chain Excel file (.xlsx)",
    type=["xlsx"],
    help="Sheets and columns are auto-detected. Supports fuzzy column name matching.",
)

if uploaded is None:
    st.info(
        "👆 Upload an `.xlsx` file to begin. Expected columns (flexible naming): "
        "Product, SKU, Category, Warehouse, Date, Sales, Stock, Purchase, "
        "Lead Time, Cost, Selling Price, Supplier."
    )
    st.stop()

# ── Read file ────────────────────────────────────────────────────────────────
with st.spinner("Reading Excel file..."):
    sheets = read_excel(uploaded)

if not sheets:
    st.error("Could not read the Excel file. Please check the file format.")
    st.stop()

sheet_name, raw_df = auto_select_sheet(sheets)

st.success(f"✅ Loaded sheet **{sheet_name}** — {len(raw_df):,} rows × {len(raw_df.columns)} columns")

# ── Column mapping ────────────────────────────────────────────────────────────
mapped_df, col_mapping, missing_cols = map_columns(raw_df)

with st.expander("🔍 Column Mapping Details", expanded=False):
    col1, col2 = st.columns(2)
    with col1:
        st.write("**Detected mappings:**")
        mapping_display = {k: v for k, v in col_mapping.items()}
        st.json(mapping_display)
    with col2:
        if missing_cols:
            st.warning(f"Columns not found (predictions may be partial): `{'`, `'.join(missing_cols)}`")
        else:
            st.success("All expected columns were detected.")

    st.write("**Preview (first 5 rows):**")
    st.dataframe(mapped_df.head(), use_container_width=True)

if mapped_df.empty or len(mapped_df.columns) == 0:
    st.error("No recognisable columns found. Please check your Excel file headers.")
    st.stop()

# ─── Run prediction engine ────────────────────────────────────────────────────
with st.spinner("Running prediction engine..."):
    metrics = build_summary(mapped_df)

# ─── Run scoring engine ───────────────────────────────────────────────────────
score_result = calculate_score(metrics)

# ─── Run recommendation engine ────────────────────────────────────────────────
rec_df = generate_recommendations(metrics, score_result)


# ═════════════════════════════════════════════════════════════════════════════
# SECTION 2 — AI ANALYSIS / PREDICTION SUMMARY
# ═════════════════════════════════════════════════════════════════════════════
st.markdown('<div class="section-title">② AI Analysis — Prediction Summary</div>', unsafe_allow_html=True)

# Top KPI cards
c1, c2, c3, c4, c5 = st.columns(5)

with c1:
    st.markdown(metric_card(
        "Total SKUs", str(metrics["total_products"]), "analyzed",
    ), unsafe_allow_html=True)

with c2:
    high_so = metrics["high_stockout"]
    color   = "#EF4444" if high_so > 0 else "#10B981"
    st.markdown(metric_card(
        "High Stockout Risk", str(high_so), "SKUs critical",
        border_color=color,
    ), unsafe_allow_html=True)

with c3:
    oc    = metrics["overstock_count"]
    color = "#F59E0B" if oc > 0 else "#10B981"
    st.markdown(metric_card(
        "Overstocked", str(oc), "SKUs",
        border_color=color,
    ), unsafe_allow_html=True)

with c4:
    dc    = metrics["dead_stock_count"]
    color = "#F59E0B" if dc > 0 else "#10B981"
    st.markdown(metric_card(
        "Dead Stock", str(dc), "SKUs",
        border_color=color,
    ), unsafe_allow_html=True)

with c5:
    cap = metrics["total_tied_capital"]
    st.markdown(metric_card(
        "Capital Tied (Overstock)",
        f"Rp {cap/1_000_000:.1f}M" if cap >= 1_000_000 else format_currency(cap),
        "working capital at risk",
        border_color="#8B5CF6",
    ), unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)

# ── Detail tabs ───────────────────────────────────────────────────────────────
tab_forecast, tab_stockout, tab_overstock, tab_dead, tab_lead = st.tabs([
    "📈 Demand Forecast",
    "⚠️ Stockout Risk",
    "📦 Overstock",
    "💀 Dead Stock",
    "⏱️ Lead Time",
])

with tab_forecast:
    df_fc = metrics.get("_forecast", pd.DataFrame())
    if df_fc.empty:
        st.info("Not enough sales data to generate forecasts.")
    else:
        id_col = df_fc.columns[0]
        fig = px.bar(
            df_fc, x=id_col, y="forecast_demand",
            color="method",
            color_discrete_map={"Linear Regression": "#3B82F6", "Rolling Average": "#8B5CF6", "No Data": "#CBD5E1"},
            labels={"forecast_demand": "Forecast Qty", id_col: "Product/SKU"},
            title="Predicted Next-Period Demand by SKU",
        )
        fig.update_layout(
            height=360, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            xaxis_tickangle=-35,
        )
        st.plotly_chart(fig, use_container_width=True)
        st.dataframe(df_fc, use_container_width=True, hide_index=True)

with tab_stockout:
    df_so = metrics.get("_stockout", pd.DataFrame())
    if df_so.empty:
        st.info("Stockout analysis requires 'sales' and 'stock' columns.")
    else:
        id_col = df_so.columns[0]
        color_map = {"HIGH": "#EF4444", "MEDIUM": "#F59E0B", "LOW": "#10B981"}
        fig = px.scatter(
            df_so, x="days_of_inventory", y="daily_sales",
            color="stockout_risk",
            color_discrete_map=color_map,
            hover_name=id_col,
            size="daily_sales",
            size_max=30,
            labels={"days_of_inventory": "Days of Inventory", "daily_sales": "Daily Sales"},
            title="Stockout Risk Matrix",
        )
        fig.update_layout(height=360, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="#F8FAFC")
        st.plotly_chart(fig, use_container_width=True)

        # Styled table
        def highlight_risk(val):
            colors = {"HIGH": "background-color:#FEE2E2", "MEDIUM": "background-color:#FEF3C7", "LOW": "background-color:#D1FAE5"}
            return colors.get(str(val).upper(), "")

        st.dataframe(
            df_so.style.applymap(highlight_risk, subset=["stockout_risk"]),
            use_container_width=True, hide_index=True,
        )

with tab_overstock:
    df_ov = metrics.get("_overstock", pd.DataFrame())
    if df_ov.empty:
        st.info("Overstock analysis requires 'sales' and 'stock' columns.")
    else:
        id_col = df_ov.columns[0]
        over_only = df_ov[df_ov["overstock"] == True]
        if over_only.empty:
            st.success("✅ No overstocked SKUs detected.")
        else:
            fig = px.bar(
                over_only, x=id_col, y="excess_qty",
                color_discrete_sequence=["#F59E0B"],
                title="Excess Quantity by SKU (Overstocked Only)",
                labels={"excess_qty": "Excess Units"},
            )
            fig.update_layout(height=340, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="#F8FAFC",
                              xaxis_tickangle=-35)
            st.plotly_chart(fig, use_container_width=True)

        st.dataframe(df_ov, use_container_width=True, hide_index=True)

with tab_dead:
    df_dd = metrics.get("_dead", pd.DataFrame())
    if df_dd.empty:
        st.info("Dead stock analysis requires a 'sales' column.")
    else:
        dead_only = df_dd[df_dd["dead_stock"] == True]
        total_d   = len(dead_only)
        active    = len(df_dd) - total_d

        fig = go.Figure(go.Pie(
            labels=["Active", "Dead Stock"],
            values=[active, total_d],
            marker_colors=["#3B82F6", "#EF4444"],
            hole=0.5,
            textinfo="label+percent",
        ))
        fig.update_layout(height=300, paper_bgcolor="rgba(0,0,0,0)", showlegend=True,
                          title="Active vs Dead Stock SKUs")
        st.plotly_chart(fig, use_container_width=True)
        st.dataframe(df_dd, use_container_width=True, hide_index=True)

with tab_lead:
    df_lt = metrics.get("_lead", pd.DataFrame())
    if df_lt.empty:
        st.info("Lead time analysis requires a 'lead_time' column.")
    else:
        id_col = df_lt.columns[0]
        color_map = {"HIGH": "#EF4444", "MEDIUM": "#F59E0B", "LOW": "#10B981", "UNKNOWN": "#CBD5E1"}
        fig = px.bar(
            df_lt, x=id_col, y=["avg_lead_time", "days_of_inventory"],
            barmode="group",
            color_discrete_map={"avg_lead_time": "#EF4444", "days_of_inventory": "#3B82F6"},
            title="Lead Time vs Days of Inventory",
            labels={"value": "Days", "variable": "Metric"},
        )
        fig.update_layout(height=360, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="#F8FAFC",
                          xaxis_tickangle=-35)
        st.plotly_chart(fig, use_container_width=True)
        st.dataframe(df_lt, use_container_width=True, hide_index=True)


# ═════════════════════════════════════════════════════════════════════════════
# SECTION 3 — BUSINESS HEALTH SCORE
# ═════════════════════════════════════════════════════════════════════════════
st.markdown('<div class="section-title">③ Business Health Score</div>', unsafe_allow_html=True)

left, right = st.columns([1, 1])

with left:
    gauge_fig = render_gauge(score_result["score"], score_result["label"], score_result["color"])
    st.plotly_chart(gauge_fig, use_container_width=True)

with right:
    bar_fig = render_component_bar(score_result["components"])
    st.write("**Score Breakdown**")
    st.plotly_chart(bar_fig, use_container_width=True)

# Explanation bullets
st.markdown("**What this score means:**")
for line in score_result["explanation"]:
    st.markdown(f"- {line}")


# ═════════════════════════════════════════════════════════════════════════════
# SECTION 4 — RECOMMENDATIONS TABLE
# ═════════════════════════════════════════════════════════════════════════════
st.markdown('<div class="section-title">④ Recommendations</div>', unsafe_allow_html=True)

st.dataframe(
    rec_df,
    use_container_width=True,
    hide_index=True,
    column_config={
        "Priority":         st.column_config.TextColumn("Priority", width="small"),
        "Problem":          st.column_config.TextColumn("Problem", width="medium"),
        "Financial Impact": st.column_config.TextColumn("Financial Impact", width="medium"),
        "Business Impact":  st.column_config.TextColumn("Business Impact", width="medium"),
        "Suggested Action": st.column_config.TextColumn("Suggested Action", width="large"),
    },
)


# ═════════════════════════════════════════════════════════════════════════════
# SECTION 5 — AI CONSULTANT & INTERACTIVE CHAT
# ═════════════════════════════════════════════════════════════════════════════
st.markdown('<div class="section-title">⑤ AI Advisor & Chatbot</div>', unsafe_allow_html=True)

tab_report, tab_chat = st.tabs([
    "📋 Laporan Strategis", 
    "💬 Konsultasi Interaktif"
])

with tab_report:
    ai_clicked = st.button("🤖 Generate AI Consultant Report", type="primary")
    
    if "ai_report_content" not in st.session_state:
        st.session_state.ai_report_content = None

    if ai_clicked:
        with st.spinner("Consulting AI Senior Supply Chain Advisor..."):
            success, ai_response = get_ai_recommendations(metrics, score_result)
            if success:
                st.session_state.ai_report_content = ai_response
            else:
                st.error(ai_response)

    if st.session_state.ai_report_content:
        st.markdown('<div class="ai-report">', unsafe_allow_html=True)
        st.markdown("**AI Senior Supply Chain Consultant — Strategic Report**")
        st.markdown("---")
        st.markdown(st.session_state.ai_report_content)
        st.markdown("</div>", unsafe_allow_html=True)
    else:
        if not ai_clicked:
            st.info("Click the button above to generate a personalised AI consultant report based on your data.")

with tab_chat:
    st.markdown("### 💬 Konsultasi Rantai Pasok Interaktif")
    st.markdown(
        "Tanyakan apa saja tentang data rantai pasok Anda. "
        "AI akan secara otomatis **menjalankan kode Python** pada dataset Anda untuk menjawab pertanyaan kuantitatif secara *real-time*."
    )

    if "chat_messages" not in st.session_state:
        st.session_state.chat_messages = []

    # Tampilkan riwayat chat
    for message in st.session_state.chat_messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    if chat_prompt := st.chat_input("Contoh: 'Produk mana yang paling kritis kehabisan stok?' atau 'Tampilkan 5 SKU dengan tied capital tertinggi'...", key="chat1"):
        st.session_state.chat_messages.append({"role": "user", "content": chat_prompt})
        
        with st.chat_message("user"):
            st.markdown(chat_prompt)

        with st.chat_message("assistant"):
            status = st.status("💡 Sedang Menganalisis Data...", expanded=True)
            final_response = ""
            error_occurred = False

            # Panggil ReAct Agent — AI akan memilih sendiri apakah perlu eksekusi kode atau tidak
            ragas_scores = None
            for trace in get_pandas_agent_response(chat_prompt, mapped_df, st.session_state.chat_messages[:-1]):
                if trace["type"] == "thought":
                    if trace["code"].startswith("#"):
                        status.update(label=trace["code"])
                    else:
                        with status:
                            st.code(trace["code"], language="python")
                elif trace["type"] == "observation":
                    with status:
                        st.text(trace.get("result", ""))
                elif trace["type"] == "final_answer":
                    final_response = trace["content"]
                elif trace["type"] == "ragas":
                    ragas_scores = trace["scores"]
                elif trace["type"] == "error":
                    status.update(label="❌ Terjadi Kesalahan", state="error", expanded=True)
                    st.error(trace["content"])
                    error_occurred = True
                    break

            if not error_occurred and final_response:
                status.update(label="✅ Analisis Selesai", state="complete", expanded=False)
                st.markdown(final_response)
                st.session_state.chat_messages.append({"role": "assistant", "content": final_response})

                # Tampilkan RAGAS evaluation card
                if ragas_scores:
                    def _score_color(s: float) -> str:
                        if s >= 0.75: return "#22C55E"   # hijau
                        if s >= 0.5:  return "#F59E0B"   # kuning
                        return "#EF4444"                  # merah

                    def _score_label(s: float) -> str:
                        if s >= 0.75: return "Baik"
                        if s >= 0.5:  return "Cukup"
                        return "Rendah"

                    overall = ragas_scores["overall"]
                    faith   = ragas_scores["faithfulness"]
                    relev   = ragas_scores["answer_relevancy"]
                    ctxu    = ragas_scores["context_utilization"]

                    st.markdown(
                        f"""
<div style="margin-top:10px;padding:12px 16px;border-radius:10px;background:#F8FAFC;
            border:1px solid #E2E8F0;font-size:0.82rem;">
  <div style="font-weight:700;color:#64748B;margin-bottom:8px;letter-spacing:0.04em;">
    RAGAS EVALUATION
  </div>
  <div style="display:flex;gap:12px;flex-wrap:wrap;">
    <div style="flex:1;min-width:90px;text-align:center;padding:8px;background:white;
                border-radius:8px;border:1px solid #E2E8F0;">
      <div style="font-size:1.3rem;font-weight:800;color:{_score_color(faith)}">{faith:.0%}</div>
      <div style="color:#94A3B8;font-size:0.75rem;margin-top:2px;">Faithfulness</div>
      <div style="color:{_score_color(faith)};font-size:0.72rem;">{_score_label(faith)}</div>
    </div>
    <div style="flex:1;min-width:90px;text-align:center;padding:8px;background:white;
                border-radius:8px;border:1px solid #E2E8F0;">
      <div style="font-size:1.3rem;font-weight:800;color:{_score_color(relev)}">{relev:.0%}</div>
      <div style="color:#94A3B8;font-size:0.75rem;margin-top:2px;">Answer Relevancy</div>
      <div style="color:{_score_color(relev)};font-size:0.72rem;">{_score_label(relev)}</div>
    </div>
    <div style="flex:1;min-width:90px;text-align:center;padding:8px;background:white;
                border-radius:8px;border:1px solid #E2E8F0;">
      <div style="font-size:1.3rem;font-weight:800;color:{_score_color(ctxu)}">{ctxu:.0%}</div>
      <div style="color:#94A3B8;font-size:0.75rem;margin-top:2px;">Context Utilization</div>
      <div style="color:{_score_color(ctxu)};font-size:0.72rem;">{_score_label(ctxu)}</div>
    </div>
    <div style="flex:1;min-width:90px;text-align:center;padding:8px;background:white;
                border-radius:8px;border:1px solid #3B82F6;">
      <div style="font-size:1.3rem;font-weight:800;color:{_score_color(overall)}">{overall:.0%}</div>
      <div style="color:#94A3B8;font-size:0.75rem;margin-top:2px;">Overall Score</div>
      <div style="color:{_score_color(overall)};font-size:0.72rem;">{_score_label(overall)}</div>
    </div>
  </div>
</div>
                        """,
                        unsafe_allow_html=True,
                    )
            elif error_occurred:
                st.session_state.chat_messages.pop()

    if st.session_state.chat_messages:
        if st.button("🧹 Hapus Riwayat Diskusi", key="clear_chat_button"):
            st.session_state.chat_messages = []
            st.rerun()


# ─────────────────────────────────────────────────────────────────────────────
# Footer
# ─────────────────────────────────────────────────────────────────────────────
st.markdown("---")
st.markdown(
    "<div style='text-align:center;color:#94A3B8;font-size:0.8rem;'>"
    "Supply Chain Intelligence Platform · Powered by Python & Streamlit"
    "</div>",
    unsafe_allow_html=True,
)
