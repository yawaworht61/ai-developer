from __future__ import annotations

import matplotlib.pyplot as plt
import pandas as pd


def expense_category_chart(category_df: pd.DataFrame):
    fig, ax = plt.subplots(figsize=(7, 4))
    top = category_df.head(8).copy()
    ax.bar(top["category"], top["amount"])
    ax.set_title("Expense by Category")
    ax.set_xlabel("Category")
    ax.set_ylabel("Amount")
    ax.tick_params(axis="x", rotation=45)
    fig.tight_layout()
    return fig


def monthly_cashflow_chart(monthly_df: pd.DataFrame):
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.plot(monthly_df["month"], monthly_df["income"], marker="o", label="Income")
    ax.plot(monthly_df["month"], monthly_df["expense"], marker="o", label="Expense")
    ax.plot(monthly_df["month"], monthly_df["balance"], marker="o", label="Balance")
    ax.axhline(0, linewidth=1)
    ax.set_title("Monthly Cashflow")
    ax.set_xlabel("Month")
    ax.set_ylabel("Amount")
    ax.legend()
    ax.tick_params(axis="x", rotation=45)
    fig.tight_layout()
    return fig
