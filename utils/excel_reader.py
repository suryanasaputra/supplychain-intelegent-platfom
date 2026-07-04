"""
Excel Reader Utility
Handles reading and auto-detecting sheets from uploaded Excel files.
Uses fuzzy matching to recognize column names regardless of formatting.
"""

import pandas as pd
from thefuzz import process
import streamlit as st


# Canonical column names and their aliases for fuzzy matching
COLUMN_ALIASES = {
    "product":       ["product", "product name", "nama produk", "item", "item name", "goods"],
    "sku":           ["sku", "item code", "kode produk", "product code", "article", "part number"],
    "category":      ["category", "kategori", "group", "type", "product type", "segment"],
    "warehouse":     ["warehouse", "gudang", "location", "lokasi", "depot", "store"],
    "date":          ["date", "tanggal", "periode", "period", "month", "bulan"],
    "sales":         ["sales", "penjualan", "qty sold", "quantity sold", "units sold", "sold"],
    "stock":         ["stock", "stok", "inventory", "inventori", "on hand", "closing stock", "qty on hand"],
    "purchase":      ["purchase", "pembelian", "receipt", "incoming", "replenishment", "order qty"],
    "lead_time":     ["lead time", "lead_time", "lt", "supplier lead time", "procurement time"],
    "cost":          ["cost", "harga pokok", "hpp", "cogs", "unit cost", "purchase price"],
    "selling_price": ["selling price", "harga jual", "price", "retail price", "unit price"],
    "supplier":      ["supplier", "vendor", "pemasok", "distributor"],
}

SCORE_THRESHOLD = 70  # Minimum fuzzy match score to accept a column mapping


def read_excel(uploaded_file) -> dict[str, pd.DataFrame]:
    """
    Read all sheets from an uploaded Excel file.
    Returns a dict of {sheet_name: DataFrame}.
    """
    try:
        xl = pd.ExcelFile(uploaded_file, engine="openpyxl")
        sheets = {}
        for sheet in xl.sheet_names:
            df = xl.parse(sheet)
            df.dropna(how="all", inplace=True)   # drop fully empty rows
            df.dropna(axis=1, how="all", inplace=True)  # drop fully empty cols
            df.columns = df.columns.astype(str).str.strip()
            sheets[sheet] = df
        return sheets
    except Exception as e:
        st.error(f"Failed to read Excel file: {e}")
        return {}


def auto_select_sheet(sheets: dict[str, pd.DataFrame]) -> tuple[str, pd.DataFrame]:
    """
    If only one sheet exists, return it.
    Otherwise let the user pick via a selectbox.
    """
    if len(sheets) == 1:
        name = list(sheets.keys())[0]
        return name, sheets[name]

    chosen = st.selectbox("Multiple sheets detected — select one:", list(sheets.keys()))
    return chosen, sheets[chosen]


def map_columns(df: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, str], list[str]]:
    """
    Use fuzzy matching to map actual column names to canonical names.
    Returns:
        - renamed DataFrame (canonical columns only)
        - mapping dict {canonical: original}
        - list of canonical columns that were NOT found
    """
    actual_cols = list(df.columns)
    mapping = {}       # canonical -> original column name
    missing = []

    for canonical, aliases in COLUMN_ALIASES.items():
        # Build a flat list of alias strings to match against
        best_match = None
        best_score = 0

        for col in actual_cols:
            col_lower = col.lower().strip()
            # Try matching the actual column against all aliases
            match, score = process.extractOne(col_lower, aliases)
            if score > best_score:
                best_score = score
                best_match = col

        if best_score >= SCORE_THRESHOLD:
            mapping[canonical] = best_match
        else:
            missing.append(canonical)

    # Build renamed dataframe with only mapped columns
    reverse = {v: k for k, v in mapping.items()}
    mapped_df = df.rename(columns=reverse)

    # Keep only canonical columns that exist
    keep = [c for c in COLUMN_ALIASES.keys() if c in mapped_df.columns]
    mapped_df = mapped_df[keep].copy()

    return mapped_df, mapping, missing
