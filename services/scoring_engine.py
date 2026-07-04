"""
Business Health Scoring Engine
Calculates a 0–100 score from supply chain metrics using weighted components.
"""

import numpy as np
from utils.helpers import safe_divide


# ── Weights ───────────────────────────────────────────────────────────────────
WEIGHTS = {
    "demand_stability":   0.25,
    "inventory_turnover": 0.25,
    "stockout_risk":      0.20,
    "overstock":          0.15,
    "dead_stock":         0.15,
}


def calculate_score(metrics: dict) -> dict:
    """
    Given the metrics dict from prediction_engine.build_summary(),
    return a dict with:
        score        (0-100 float)
        components   {name: (raw_score, weight, weighted)}
        label        e.g. "Good"
        color        hex string
        explanation  list of strings
    """
    total_products = max(metrics.get("total_products", 1), 1)

    # ── 1. Demand Stability (lower CV = more stable = higher score) ───────────
    cv = metrics.get("demand_cv", 1.0)
    # CV 0 → 100 pts,  CV >= 2 → 0 pts (linear interpolation)
    demand_stability_score = max(0.0, min(100.0, (1 - cv / 2) * 100))

    # ── 2. Inventory Turnover (higher = better, cap at 12x annual) ───────────
    turnover = metrics.get("inventory_turnover", 0.0)
    turnover_score = min(100.0, (turnover / 12) * 100)

    # ── 3. Stockout Risk (fewer HIGH risks = higher score) ────────────────────
    high_so   = metrics.get("high_stockout", 0)
    med_so    = metrics.get("medium_stockout", 0)
    so_penalty = (high_so * 2 + med_so * 1) / (total_products * 2) if total_products else 0
    stockout_score = max(0.0, (1 - so_penalty) * 100)

    # ── 4. Overstock (fewer overstocked SKUs = higher score) ─────────────────
    overstock_count = metrics.get("overstock_count", 0)
    overstock_ratio = safe_divide(overstock_count, total_products, 0)
    overstock_score = max(0.0, (1 - overstock_ratio) * 100)

    # ── 5. Dead Stock ─────────────────────────────────────────────────────────
    dead_count = metrics.get("dead_stock_count", 0)
    dead_ratio = safe_divide(dead_count, total_products, 0)
    dead_score = max(0.0, (1 - dead_ratio) * 100)

    # ── Weighted Total ────────────────────────────────────────────────────────
    components = {
        "Demand Stability":   (demand_stability_score, WEIGHTS["demand_stability"]),
        "Inventory Turnover": (turnover_score,          WEIGHTS["inventory_turnover"]),
        "Stockout Risk":      (stockout_score,           WEIGHTS["stockout_risk"]),
        "Overstock Control":  (overstock_score,          WEIGHTS["overstock"]),
        "Dead Stock Control": (dead_score,               WEIGHTS["dead_stock"]),
    }

    total_score = sum(s * w for s, w in components.values())
    total_score = round(min(100.0, max(0.0, total_score)), 1)

    label, color = _label(total_score)

    explanation = _explain(
        total_score, demand_stability_score, turnover_score,
        stockout_score, overstock_score, dead_score,
        high_so, med_so, overstock_count, dead_count, total_products
    )

    return {
        "score":      total_score,
        "label":      label,
        "color":      color,
        "components": components,
        "explanation": explanation,
    }


def _label(score: float) -> tuple[str, str]:
    if score >= 80:
        return "Excellent", "#10B981"
    elif score >= 60:
        return "Good", "#3B82F6"
    elif score >= 40:
        return "Warning", "#F59E0B"
    else:
        return "Critical", "#EF4444"


def _explain(score, demand, turnover, stockout, overstock, dead,
             high_so, med_so, oc, dc, total) -> list[str]:
    """Generate human-readable explanation bullets."""
    lines = []

    if demand >= 75:
        lines.append("✅ Demand pattern is stable across your product portfolio.")
    elif demand >= 50:
        lines.append("⚠️ Demand variability is moderate — review seasonal products.")
    else:
        lines.append("🔴 High demand volatility detected. Forecasting accuracy may be low.")

    if turnover >= 75:
        lines.append("✅ Inventory is turning over efficiently.")
    elif turnover >= 40:
        lines.append("⚠️ Inventory turnover is average. Consider tightening reorder cycles.")
    else:
        lines.append("🔴 Low inventory turnover — capital may be tied up in slow-moving stock.")

    if high_so > 0:
        lines.append(f"🔴 {high_so} SKU(s) at HIGH stockout risk — immediate action required.")
    if med_so > 0:
        lines.append(f"⚠️ {med_so} SKU(s) at MEDIUM stockout risk — monitor closely.")

    if oc > 0:
        lines.append(f"⚠️ {oc} SKU(s) are overstocked — review purchasing orders.")
    else:
        lines.append("✅ No overstock detected.")

    if dc > 0:
        lines.append(f"⚠️ {dc} SKU(s) identified as dead stock — consider clearance or write-off.")
    else:
        lines.append("✅ No dead stock detected.")

    return lines
