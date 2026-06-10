from __future__ import annotations

from pathlib import Path
from typing import BinaryIO

import pandas as pd

REQUIRED_TRANSACTION_COLUMNS = {"date", "type", "category", "description", "amount"}
REQUIRED_BUDGET_COLUMNS = {"category", "monthly_budget"}
VALID_TYPES = {"income", "expense"}


def _read_csv(source: str | Path | BinaryIO) -> pd.DataFrame:
    return pd.read_csv(source)


def load_transactions(source: str | Path | BinaryIO) -> pd.DataFrame:
    df = _read_csv(source)
    df.columns = [str(col).strip().lower() for col in df.columns]

    missing = REQUIRED_TRANSACTION_COLUMNS - set(df.columns)
    if missing:
        raise ValueError(f"Missing transaction columns: {sorted(missing)}")

    df = df[list(REQUIRED_TRANSACTION_COLUMNS)].copy()
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df["amount"] = pd.to_numeric(df["amount"], errors="coerce")
    df["type"] = df["type"].astype(str).str.lower().str.strip()
    df["category"] = df["category"].astype(str).str.lower().str.strip()
    df["description"] = df["description"].fillna("General transaction").astype(str).str.strip()

    if df["date"].isna().any():
        raise ValueError("Some transactions contain invalid dates.")
    if df["amount"].isna().any():
        raise ValueError("Some transactions contain invalid amounts.")
    if (df["amount"] <= 0).any():
        raise ValueError("All transaction amounts must be greater than zero.")

    invalid_types = sorted(set(df["type"]) - VALID_TYPES)
    if invalid_types:
        raise ValueError(f"Invalid transaction types: {invalid_types}")

    df = df.sort_values("date").reset_index(drop=True)
    return df


def load_budgets(source: str | Path | BinaryIO) -> pd.DataFrame:
    df = _read_csv(source)
    df.columns = [str(col).strip().lower() for col in df.columns]

    missing = REQUIRED_BUDGET_COLUMNS - set(df.columns)
    if missing:
        raise ValueError(f"Missing budget columns: {sorted(missing)}")

    df = df[["category", "monthly_budget"]].copy()
    df["category"] = df["category"].astype(str).str.lower().str.strip()
    df["monthly_budget"] = pd.to_numeric(df["monthly_budget"], errors="coerce")

    if df["monthly_budget"].isna().any():
        raise ValueError("Some budget values are invalid.")
    if (df["monthly_budget"] < 0).any():
        raise ValueError("Budget values cannot be negative.")

    return df.sort_values("category").reset_index(drop=True)
