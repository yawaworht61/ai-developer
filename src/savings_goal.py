from __future__ import annotations

import pandas as pd

from src.finance_analysis import monthly_cashflow


def evaluate_savings_goal(
    df: pd.DataFrame,
    target_amount: float,
    current_saved: float,
    target_months: int,
) -> dict[str, float | str]:
    remaining = max(0.0, target_amount - current_saved)
    months = max(1, int(target_months))
    required_monthly = remaining / months
    monthly = monthly_cashflow(df)
    average_balance = float(monthly["balance"].mean()) if not monthly.empty else 0.0

    if average_balance >= required_monthly:
        status = "likely feasible"
    elif average_balance >= required_monthly * 0.75:
        status = "possible with adjustment"
    else:
        status = "difficult under current pattern"

    return {
        "remaining": remaining,
        "required_monthly_saving": required_monthly,
        "average_monthly_balance": average_balance,
        "status": status,
    }
