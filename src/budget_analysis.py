from __future__ import annotations

import pandas as pd


def compare_budget(df: pd.DataFrame, budget_df: pd.DataFrame, month: str | None = None) -> pd.DataFrame:
    expense = df[df["type"] == "expense"].copy()
    if month and month != "All months average":
        expense = expense[expense["date"].dt.to_period("M").astype(str) == month]
        divisor = 1
    else:
        month_count = max(1, df["date"].dt.to_period("M").nunique())
        divisor = month_count

    actual = expense.groupby("category", as_index=False)["amount"].sum()
    actual["actual_spending"] = actual["amount"] / divisor
    actual = actual[["category", "actual_spending"]]

    out = budget_df.merge(actual, on="category", how="left").fillna({"actual_spending": 0.0})
    out["difference"] = out["monthly_budget"] - out["actual_spending"]
    out["status"] = out["difference"].apply(lambda x: "under budget" if x >= 0 else "over budget")
    return out.sort_values("difference").reset_index(drop=True)


def over_budget_rows(budget_comparison: pd.DataFrame) -> pd.DataFrame:
    return budget_comparison[budget_comparison["status"] == "over budget"].copy()
