from __future__ import annotations

import os
from dataclasses import dataclass

import pandas as pd
from dotenv import load_dotenv

from src.budget_analysis import compare_budget
from src.finance_analysis import calculate_summary, expense_by_category, format_idr, monthly_cashflow
from src.savings_goal import evaluate_savings_goal

DISCLAIMER = "This is educational budgeting guidance, not professional financial advice."


@dataclass
class AIResult:
    text: str
    prompt_summary: str
    used_model: bool


def _top_rows(df: pd.DataFrame, amount_col: str, n: int = 5) -> str:
    if df.empty:
        return "none"
    lines = []
    for _, row in df.head(n).iterrows():
        lines.append(f"- {row['category']}: {format_idr(float(row[amount_col]))}")
    return "\n".join(lines)


def build_financial_context(df: pd.DataFrame, budget_df: pd.DataFrame | None = None) -> str:
    summary = calculate_summary(df)
    monthly = monthly_cashflow(df)
    category = expense_by_category(df)

    lines = [
        "Currency: IDR",
        f"Total income: {format_idr(summary['income'])}",
        f"Total expense: {format_idr(summary['expense'])}",
        f"Balance: {format_idr(summary['balance'])}",
        f"Savings rate: {summary['savings_rate']:.1%}",
        "",
        "Monthly cashflow:",
    ]
    for _, row in monthly.iterrows():
        lines.append(
            f"- {row['month']}: income {format_idr(row['income'])}, expense {format_idr(row['expense'])}, balance {format_idr(row['balance'])}"
        )

    lines.extend(["", "Top expense categories:", _top_rows(category, "amount")])

    if budget_df is not None and not budget_df.empty:
        budget = compare_budget(df, budget_df)
        over = budget[budget["status"] == "over budget"].copy()
        lines.extend(["", "Over budget categories:", _top_rows(over, "actual_spending")])

    return "\n".join(lines)


def _base_prompt(context: str, task: str) -> str:
    return f"""
You are a personal budgeting assistant inside a local finance dashboard.

Rules:
- Use only the provided summary.
- Do not invent transactions, accounts, merchants, or income sources.
- Mention uncertainty if missing income, grocery, cash, or routine spending records may affect the analysis.
- Do not provide professional financial, investment, tax, or legal advice.
- Keep the answer concise and practical.
- Return 5 to 7 bullet points.

Financial summary:
{context}

Task:
{task}

Required closing sentence:
{DISCLAIMER}
""".strip()


def _call_gemini(prompt: str) -> str | None:
    load_dotenv()
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    model_name = os.getenv("GEMINI_MODEL", "gemini-1.5-flash").strip()
    if not api_key:
        return None
    try:
        import google.generativeai as genai

        genai.configure(api_key=api_key)
        model = genai.GenerativeModel(model_name)
        response = model.generate_content(prompt)
        return response.text.strip()
    except Exception as exc:
        return f"AI API failed. Showing fallback advice instead. Error: {exc}"


def _fallback_advice(context: str, task: str) -> str:
    return "\n".join([
        "- Review the largest expense categories first because they have the greatest impact on the budget.",
        "- Check any month with a negative balance and identify whether it came from one time spending or missing income records.",
        "- Compare actual spending against category budgets before cutting essential expenses.",
        "- Treat this analysis as dependent on recorded transactions. Missing cash, groceries, or income entries may change the result.",
        "- Use the savings goal result to decide whether the target month should be extended or the monthly saving amount should be increased.",
        f"- {DISCLAIMER}",
    ])


def generate_budget_advice(df: pd.DataFrame, budget_df: pd.DataFrame | None = None) -> AIResult:
    context = build_financial_context(df, budget_df)
    task = "Generate practical budget advice for next month. Mention deficit months and over budget categories if present."
    prompt = _base_prompt(context, task)
    ai_text = _call_gemini(prompt)
    used_model = bool(ai_text and not ai_text.startswith("AI API failed"))
    return AIResult(ai_text if used_model else _fallback_advice(context, task), context, used_model)


def explain_overspending_month(df: pd.DataFrame, budget_df: pd.DataFrame | None, selected_month: str) -> AIResult:
    month_df = df[df["date"].dt.to_period("M").astype(str) == selected_month].copy()
    context = build_financial_context(month_df, budget_df)
    task = f"Explain the main causes of overspending for {selected_month}. Include possible data quality issues."
    prompt = _base_prompt(context, task)
    ai_text = _call_gemini(prompt)
    used_model = bool(ai_text and not ai_text.startswith("AI API failed"))
    return AIResult(ai_text if used_model else _fallback_advice(context, task), context, used_model)


def create_savings_plan(
    df: pd.DataFrame,
    goal_name: str,
    target_amount: float,
    current_saved: float,
    target_months: int,
) -> AIResult:
    goal = evaluate_savings_goal(df, target_amount, current_saved, target_months)
    context = build_financial_context(df)
    goal_context = "\n".join([
        context,
        "",
        f"Savings goal: {goal_name}",
        f"Target amount: {format_idr(target_amount)}",
        f"Current saved amount: {format_idr(current_saved)}",
        f"Remaining amount: {format_idr(goal['remaining'])}",
        f"Target months: {target_months}",
        f"Required monthly saving: {format_idr(goal['required_monthly_saving'])}",
        f"Average monthly balance: {format_idr(goal['average_monthly_balance'])}",
        f"Feasibility status: {goal['status']}",
    ])
    task = "Create a concise savings plan and explain whether the goal is feasible."
    prompt = _base_prompt(goal_context, task)
    ai_text = _call_gemini(prompt)
    used_model = bool(ai_text and not ai_text.startswith("AI API failed"))
    return AIResult(ai_text if used_model else _fallback_advice(goal_context, task), goal_context, used_model)
