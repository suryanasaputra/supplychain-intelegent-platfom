"""
Prediction Engine
Calculates: Demand Forecast, Stockout Risk, Overstock Risk,
Dead Stock detection, and Lead Time Analysis.
"""

import pandas as pd
import numpy as np
from sklearn.linear_model import LinearRegression
from utils.helpers import safe_divide, coerce_numeric, coerce_dates, fillna_defaults


# ── Constants ────────────────────────────────────────────────────────────────
OVERSTOCK_DAYS = 60      # inventory > 60 days demand → overstock
DEAD_STOCK_THRESHOLD = 0 # zero sales = candidate for dead stock
DEFAULT_LEAD_TIME = 7    # days, used when lead_time column is absent


def prepare(df: pd.DataFrame) -> pd.DataFrame:
    """Clean and coerce types before analysis."""
    numeric_cols = ["sales", "stock", "purchase", "cost", "selling_price", "lead_time"]
    df = coerce_numeric(df, numeric_cols)
    df = coerce_dates(df, "date")
    df = fillna_defaults(df)
    return df


# ── Demand Forecast ───────────────────────────────────────────────────────────

def forecast_demand(df: pd.DataFrame) -> pd.DataFrame:
    """
    Per SKU/product: forecast next-period demand using:
    - Linear Regression if >= 3 data points
    - Rolling average (3-period) otherwise
    Returns a summary DataFrame with columns:
    [product, forecast_demand, method]
    """
    id_col = _id_col(df)
    if "sales" not in df.columns:
        return pd.DataFrame(columns=[id_col, "forecast_demand", "method"])

    results = []
    for name, grp in df.groupby(id_col):
        sales_vals = grp["sales"].dropna().values
        n = len(sales_vals)

        if n >= 3:
            # Linear Regression over ordinal time index
            X = np.arange(n).reshape(-1, 1)
            y = sales_vals
            model = LinearRegression().fit(X, y)
            forecast = float(model.predict([[n]])[0])
            method = "Linear Regression"
        elif n > 0:
            # Rolling average of last 3 points (or fewer)
            forecast = float(np.mean(sales_vals[-3:]))
            method = "Rolling Average"
        else:
            forecast = 0.0
            method = "No Data"

        results.append({
            id_col:            name,
            "forecast_demand": max(round(forecast, 2), 0),
            "method":          method,
        })

    return pd.DataFrame(results)


# ── Stockout Risk ─────────────────────────────────────────────────────────────

def stockout_risk(df: pd.DataFrame) -> pd.DataFrame:
    """
    Per SKU: calculate days of inventory and compare to lead time.
    Risk = HIGH if days_of_inventory < lead_time, MEDIUM if < 2x, else LOW.
    """
    id_col = _id_col(df)
    required = ["stock", "sales"]
    if not all(c in df.columns for c in required):
        return pd.DataFrame(columns=[id_col, "daily_sales", "days_of_inventory",
                                     "lead_time_days", "stockout_risk"])

    # Aggregate by product
    agg = df.groupby(id_col).agg(
        total_sales=("sales", "sum"),
        periods=("sales", "count"),
        avg_stock=("stock", "mean"),
        avg_lead_time=("lead_time", "mean") if "lead_time" in df.columns else ("sales", "count"),
    ).reset_index()

    agg["daily_sales"] = agg["total_sales"] / agg["periods"].replace(0, np.nan)
    agg["days_of_inventory"] = agg["avg_stock"] / agg["daily_sales"].replace(0, np.nan)
    agg["lead_time_days"] = (
        agg["avg_lead_time"] if "lead_time" in df.columns else DEFAULT_LEAD_TIME
    )

    def classify(row):
        doi = row["days_of_inventory"]
        lt  = row["lead_time_days"] if not pd.isna(row["lead_time_days"]) else DEFAULT_LEAD_TIME
        if pd.isna(doi) or doi < lt:
            return "HIGH"
        elif doi < lt * 2:
            return "MEDIUM"
        return "LOW"

    agg["stockout_risk"] = agg.apply(classify, axis=1)
    agg = agg.fillna(0)

    keep = [id_col, "daily_sales", "days_of_inventory", "lead_time_days", "stockout_risk"]
    return agg[[c for c in keep if c in agg.columns]].round(2)


# ── Overstock Risk ────────────────────────────────────────────────────────────

def overstock_analysis(df: pd.DataFrame) -> pd.DataFrame:
    """
    Flag products where stock > OVERSTOCK_DAYS * daily_sales.
    Calculate excess quantity and estimated tied-up capital.
    """
    id_col = _id_col(df)
    if "stock" not in df.columns or "sales" not in df.columns:
        return pd.DataFrame(columns=[id_col, "overstock", "excess_qty", "tied_capital"])

    agg = df.groupby(id_col).agg(
        avg_stock=("stock", "mean"),
        total_sales=("sales", "sum"),
        periods=("sales", "count"),
        avg_cost=("cost", "mean") if "cost" in df.columns else ("sales", "count"),
    ).reset_index()

    agg["daily_sales"] = agg["total_sales"] / agg["periods"].replace(0, np.nan)
    agg["ideal_stock"] = agg["daily_sales"] * OVERSTOCK_DAYS
    agg["overstock"] = agg["avg_stock"] > agg["ideal_stock"]
    agg["excess_qty"] = (agg["avg_stock"] - agg["ideal_stock"]).clip(lower=0)
    agg["tied_capital"] = agg["excess_qty"] * (
        agg["avg_cost"] if "cost" in df.columns else 0
    )

    keep = [id_col, "avg_stock", "daily_sales", "ideal_stock", "overstock",
            "excess_qty", "tied_capital"]
    return agg[[c for c in keep if c in agg.columns]].fillna(0).round(2)


# ── Dead Stock ────────────────────────────────────────────────────────────────

def dead_stock_analysis(df: pd.DataFrame) -> pd.DataFrame:
    """
    Products with zero (or near-zero) cumulative sales are dead stock.
    Also flag products where sales have been zero for most recorded periods.
    """
    id_col = _id_col(df)
    if "sales" not in df.columns:
        return pd.DataFrame(columns=[id_col, "dead_stock", "total_sales", "zero_periods"])

    agg = df.groupby(id_col).agg(
        total_sales=("sales", "sum"),
        periods=("sales", "count"),
        zero_periods=("sales", lambda x: (x == 0).sum()),
        avg_stock=("stock", "mean") if "stock" in df.columns else ("sales", "count"),
    ).reset_index()

    # Dead stock: total sales == 0 OR > 80 % of periods have zero sales
    agg["zero_ratio"] = agg["zero_periods"] / agg["periods"].replace(0, np.nan)
    agg["dead_stock"] = (agg["total_sales"] == 0) | (agg["zero_ratio"] >= 0.8)

    keep = [id_col, "total_sales", "periods", "zero_periods", "dead_stock", "avg_stock"]
    return agg[[c for c in keep if c in agg.columns]].fillna(0).round(2)


# ── Lead Time Analysis ────────────────────────────────────────────────────────

def lead_time_analysis(df: pd.DataFrame) -> pd.DataFrame:
    """
    Compare average lead time vs days of inventory.
    Predict whether a supplier delay could cause stockout.
    """
    id_col = _id_col(df)
    if "lead_time" not in df.columns:
        return pd.DataFrame(columns=[id_col, "avg_lead_time", "days_of_inventory",
                                     "delay_risk"])

    agg = df.groupby(id_col).agg(
        avg_lead_time=("lead_time", "mean"),
        avg_stock=("stock", "mean") if "stock" in df.columns else ("lead_time", "count"),
        total_sales=("sales", "sum") if "sales" in df.columns else ("lead_time", "count"),
        periods=("sales", "count") if "sales" in df.columns else ("lead_time", "count"),
    ).reset_index()

    agg["daily_sales"] = agg["total_sales"] / agg["periods"].replace(0, np.nan)
    agg["days_of_inventory"] = agg["avg_stock"] / agg["daily_sales"].replace(0, np.nan)

    # If stock can't cover even 1.5x lead time → delay risk HIGH
    def delay_flag(row):
        doi = row["days_of_inventory"]
        lt  = row["avg_lead_time"]
        if pd.isna(doi) or pd.isna(lt):
            return "UNKNOWN"
        if doi < lt:
            return "HIGH"
        elif doi < lt * 1.5:
            return "MEDIUM"
        return "LOW"

    agg["delay_risk"] = agg.apply(delay_flag, axis=1)
    keep = [id_col, "avg_lead_time", "days_of_inventory", "delay_risk"]
    return agg[[c for c in keep if c in agg.columns]].fillna(0).round(2)


# ── Summary Metrics ───────────────────────────────────────────────────────────

def build_summary(df: pd.DataFrame) -> dict:
    """
    Build a flat metrics dict to pass to scoring and AI engines.
    """
    df = prepare(df)

    forecast_df  = forecast_demand(df)
    stockout_df  = stockout_risk(df)
    overstock_df = overstock_analysis(df)
    dead_df      = dead_stock_analysis(df)
    lead_df      = lead_time_analysis(df)

    total_products = df[_id_col(df)].nunique() if _id_col(df) in df.columns else 1

    # Stockout counts
    high_stockout = int((stockout_df["stockout_risk"] == "HIGH").sum()) if not stockout_df.empty else 0
    med_stockout  = int((stockout_df["stockout_risk"] == "MEDIUM").sum()) if not stockout_df.empty else 0

    # Overstock
    overstock_count   = int(overstock_df["overstock"].sum()) if not overstock_df.empty else 0
    total_tied_cap    = float(overstock_df["tied_capital"].sum()) if not overstock_df.empty else 0

    # Dead stock
    dead_count = int(dead_df["dead_stock"].sum()) if not dead_df.empty else 0

    # Demand stability: coefficient of variation (lower = more stable)
    cv = 0.0
    if "sales" in df.columns:
        s = df["sales"].replace(0, np.nan).dropna()
        cv = float(safe_divide(s.std(), s.mean(), fallback=1.0))

    # Inventory turnover (annualised proxy)
    turnover = 0.0
    if "sales" in df.columns and "stock" in df.columns:
        avg_stock = df["stock"].mean()
        total_sales = df["sales"].sum()
        turnover = safe_divide(total_sales, avg_stock, fallback=0.0)

    return {
        "total_products":     total_products,
        "high_stockout":      high_stockout,
        "medium_stockout":    med_stockout,
        "overstock_count":    overstock_count,
        "total_tied_capital": total_tied_cap,
        "dead_stock_count":   dead_count,
        "demand_cv":          round(cv, 4),
        "inventory_turnover": round(turnover, 4),
        # raw DataFrames for display
        "_forecast":          forecast_df,
        "_stockout":          stockout_df,
        "_overstock":         overstock_df,
        "_dead":              dead_df,
        "_lead":              lead_df,
    }


# ── Internal helpers ──────────────────────────────────────────────────────────

def _id_col(df: pd.DataFrame) -> str:
    """Return the best available product identifier column."""
    for col in ["sku", "product", "category"]:
        if col in df.columns:
            return col
    return df.columns[0] if len(df.columns) > 0 else "index"
