"""
General helper utilities: formatting, safe division, color mapping, etc.
"""

import pandas as pd
import numpy as np


def safe_divide(numerator, denominator, fallback=0.0):
    """Avoid ZeroDivisionError."""
    try:
        if denominator == 0 or pd.isna(denominator):
            return fallback
        return numerator / denominator
    except Exception:
        return fallback


def format_currency(value: float, prefix: str = "Rp") -> str:
    """Format number as currency string."""
    try:
        return f"{prefix} {value:,.0f}"
    except Exception:
        return f"{prefix} 0"


def format_number(value: float, decimals: int = 1) -> str:
    """Format number with comma separator."""
    try:
        return f"{value:,.{decimals}f}"
    except Exception:
        return "0"


def risk_color(risk: str) -> str:
    """Return hex color for risk level."""
    return {
        "HIGH":   "#EF4444",
        "MEDIUM": "#F59E0B",
        "LOW":    "#10B981",
    }.get(str(risk).upper(), "#6B7280")


def score_label(score: float) -> tuple[str, str]:
    """Return (label, color) for a 0-100 business score."""
    if score >= 80:
        return "Excellent", "#10B981"
    elif score >= 60:
        return "Good", "#3B82F6"
    elif score >= 40:
        return "Warning", "#F59E0B"
    else:
        return "Critical", "#EF4444"


def coerce_numeric(df: pd.DataFrame, cols: list[str]) -> pd.DataFrame:
    """Force listed columns to numeric, replacing errors with NaN."""
    for col in cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")
    return df


def coerce_dates(df: pd.DataFrame, col: str = "date") -> pd.DataFrame:
    """Parse date column to datetime."""
    if col in df.columns:
        df[col] = pd.to_datetime(df[col], errors="coerce")
    return df


def fillna_defaults(df: pd.DataFrame) -> pd.DataFrame:
    """Fill NaN in numeric columns with 0, strings with 'Unknown'."""
    for col in df.columns:
        if df[col].dtype == object:
            df[col] = df[col].fillna("Unknown")
        else:
            df[col] = df[col].fillna(0)
    return df
