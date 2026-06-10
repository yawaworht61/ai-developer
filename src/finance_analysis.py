from __future__ import annotations

import pandas as pd


def format_idr(value: float) -> str:
    return f"Rp {value:,.0f}".replace(",", ".")


def calculate_summary(df: pd.DataFrame) -> dict[str, float]:
    income = float(df.loc[df["type"] == "income", "amount"].sum())
    expense = float(df.loc[df["type"] == "expense", "amount"].sum())
    balance = income - expense
    savings_rate = balance / income if income > 0 else 0.0
    health_score = max(0, min(100, round(savings_rate * 100))) if income > 0 else 0
    return {
        "income": income,
        "expense": expense,
        "balance": balance,
        "savings_rate": savings_rate,
        "health_score": float(health_score),
    }


def monthly_cashflow(df: pd.DataFrame) -> pd.DataFrame:
    temp = df.copy()
    temp["month"] = temp["date"].dt.to_period("M").astype(str)
    grouped = (
        temp.groupby(["month", "type"], as_index=False)["amount"]
        .sum()
        .pivot(index="month", columns="type", values="amount")
        .fillna(0)
        .reset_index()
    )
    for col in ["income", "expense"]:
        if col not in grouped:
            grouped[col] = 0.0
    grouped["balance"] = grouped["income"] - grouped["expense"]
    return grouped[["month", "income", "expense", "balance"]]


def expense_by_category(df: pd.DataFrame) -> pd.DataFrame:
    exp = df[df["type"] == "expense"]
    if exp.empty:
        return pd.DataFrame(columns=["category", "amount"])
    return (
        exp.groupby("category", as_index=False)["amount"]
        .sum()
        .sort_values("amount", ascending=False)
        .reset_index(drop=True)
    )


def recent_transactions(df: pd.DataFrame, n: int = 20) -> pd.DataFrame:
    cols = ["date", "type", "category", "description", "amount"]
    return df[cols].sort_values("date", ascending=False).head(n).copy()


def rule_based_insights(df: pd.DataFrame) -> list[str]:
    summary = calculate_summary(df)
    monthly = monthly_cashflow(df)
    category = expense_by_category(df)
    insights: list[str] = []

    if summary["income"] <= 0:
        insights.append("No income is recorded. Check whether income entries are missing.")
    elif summary["savings_rate"] < 0:
        insights.append("Total expenses are higher than income for the loaded period.")
    elif summary["savings_rate"] < 0.1:
        insights.append("Savings rate is below 10 percent. Review flexible spending categories first.")
    else:
        insights.append("Savings rate is positive for the loaded period.")

    negative_months = monthly.loc[monthly["balance"] < 0, "month"].tolist()
    if negative_months:
        insights.append(f"Deficit month detected: {', '.join(negative_months)}.")

    if not category.empty:
        top = category.iloc[0]
        share = top["amount"] / summary["expense"] if summary["expense"] > 0 else 0
        insights.append(f"Largest expense category: {top['category']} at {format_idr(top['amount'])}, {share:.0%} of expenses.")

    insights.append("Advice depends on recorded transactions. Missing cash, grocery, or income entries can change the conclusion.")
    return insights
