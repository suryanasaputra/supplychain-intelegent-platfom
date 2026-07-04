"""
Recommendation Engine (rule-based fallback / structured table)
Generates structured recommendations from metrics without requiring an AI API call.
These appear in the Recommendation Table section.
The AI Consultant Report (markdown) is generated separately via ai_service.py.
"""

import pandas as pd
from utils.helpers import format_currency


def generate_recommendations(metrics: dict, score_result: dict) -> pd.DataFrame:
    """
    Return a DataFrame of structured recommendations with columns:
    Priority | Problem | Financial Impact | Business Impact | Suggested Action
    """
    rows = []
    total = max(metrics.get("total_products", 1), 1)

    # ── HIGH STOCKOUT ─────────────────────────────────────────────────────────
    high_so = metrics.get("high_stockout", 0)
    if high_so > 0:
        lost_sales_est = high_so * 50_000_000  # rough estimate per SKU
        rows.append({
            "Priority":         "🔴 HIGH",
            "Problem":          f"{high_so} SKU(s) at critical stockout risk",
            "Financial Impact":  format_currency(lost_sales_est) + " potential lost sales",
            "Business Impact":  "Customer service failure, loss of market share",
            "Suggested Action": "Immediately raise purchase orders; expedite deliveries from suppliers.",
        })

    # ── MEDIUM STOCKOUT ───────────────────────────────────────────────────────
    med_so = metrics.get("medium_stockout", 0)
    if med_so > 0:
        rows.append({
            "Priority":         "🟡 MEDIUM",
            "Problem":          f"{med_so} SKU(s) approaching stockout",
            "Financial Impact":  format_currency(med_so * 25_000_000) + " at risk",
            "Business Impact":  "Potential service-level deterioration within 1–2 cycles",
            "Suggested Action": "Review reorder points and trigger early replenishment for affected SKUs.",
        })

    # ── OVERSTOCK ─────────────────────────────────────────────────────────────
    oc  = metrics.get("overstock_count", 0)
    cap = metrics.get("total_tied_capital", 0)
    if oc > 0:
        rows.append({
            "Priority":         "🟡 MEDIUM",
            "Problem":          f"{oc} SKU(s) overstocked — excess inventory beyond 60-day demand",
            "Financial Impact":  format_currency(cap) + " working capital tied up",
            "Business Impact":  "Cash flow strain, increased holding & obsolescence costs",
            "Suggested Action": "Reduce incoming POs; consider inter-warehouse transfers or promotions to clear excess.",
        })

    # ── DEAD STOCK ────────────────────────────────────────────────────────────
    dc = metrics.get("dead_stock_count", 0)
    if dc > 0:
        write_off_est = dc * 15_000_000
        rows.append({
            "Priority":         "🟡 MEDIUM",
            "Problem":          f"{dc} SKU(s) with zero or near-zero sales (dead stock)",
            "Financial Impact":  format_currency(write_off_est) + " potential write-off exposure",
            "Business Impact":  "Storage cost, insurance cost, opportunity cost of warehouse space",
            "Suggested Action": "Conduct clearance campaign or write off; stop further replenishment.",
        })

    # ── LOW DEMAND STABILITY ──────────────────────────────────────────────────
    cv = metrics.get("demand_cv", 0)
    if cv > 1.0:
        rows.append({
            "Priority":         "🟡 MEDIUM",
            "Problem":          f"High demand variability (CV = {cv:.2f}) across portfolio",
            "Financial Impact":  "Forecast error leads to excess safety stock costs",
            "Business Impact":  "Inefficient replenishment, higher risk of both stockout and overstock",
            "Suggested Action": "Implement demand sensing; segregate erratic SKUs for separate planning policies.",
        })

    # ── LOW INVENTORY TURNOVER ────────────────────────────────────────────────
    it = metrics.get("inventory_turnover", 0)
    if it < 4:
        rows.append({
            "Priority":         "🟢 LOW",
            "Problem":          f"Low inventory turnover ({it:.2f}x) — capital cycling too slowly",
            "Financial Impact":  "Opportunity cost of tied working capital",
            "Business Impact":  "Reduced return on assets, higher carrying costs",
            "Suggested Action": "Set turnover targets per category; tighten Min/Max levels and review safety stock.",
        })

    # ── All green ─────────────────────────────────────────────────────────────
    if not rows:
        rows.append({
            "Priority":         "🟢 LOW",
            "Problem":          "No critical issues detected",
            "Financial Impact":  "—",
            "Business Impact":  "Supply chain is operating within acceptable parameters",
            "Suggested Action": "Continue monitoring; focus on continuous improvement initiatives.",
        })

    return pd.DataFrame(rows)
