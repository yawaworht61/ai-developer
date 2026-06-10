from __future__ import annotations

from datetime import date
from pathlib import Path

import pandas as pd
import streamlit as st

from src.ai_advisor import create_savings_plan, explain_overspending_month, generate_budget_advice
from src.budget_analysis import compare_budget
from src.data_loader import load_budgets, load_transactions
from src.finance_analysis import (
    calculate_summary,
    expense_by_category,
    format_idr,
    monthly_cashflow,
    recent_transactions,
    rule_based_insights,
)
from src.savings_goal import evaluate_savings_goal
from src.visualization import expense_category_chart, monthly_cashflow_chart

APP_ROOT = Path(__file__).parent
DEMO_TRANSACTIONS = APP_ROOT / "data" / "sample_transactions.csv"
DEMO_BUDGETS = APP_ROOT / "data" / "sample_budgets.csv"

st.set_page_config(page_title="AI Personal Finance Assistant", layout="wide")
st.title("AI Personal Finance Assistant")
st.caption("Local CSV based finance dashboard with Gen AI budgeting support.")


def ensure_state() -> None:
    if "transactions" not in st.session_state:
        st.session_state.transactions = load_transactions(DEMO_TRANSACTIONS)
    if "budgets" not in st.session_state:
        st.session_state.budgets = load_budgets(DEMO_BUDGETS)


ensure_state()

st.sidebar.header("Data")
if st.sidebar.button("Load demo data"):
    st.session_state.transactions = load_transactions(DEMO_TRANSACTIONS)
    st.session_state.budgets = load_budgets(DEMO_BUDGETS)
    st.sidebar.success("Demo data loaded")

uploaded_transactions = st.sidebar.file_uploader("Upload transactions CSV", type=["csv"])
if uploaded_transactions is not None:
    try:
        st.session_state.transactions = load_transactions(uploaded_transactions)
        st.sidebar.success("Transactions loaded")
    except Exception as exc:
        st.sidebar.error(str(exc))

uploaded_budgets = st.sidebar.file_uploader("Upload budgets CSV", type=["csv"])
if uploaded_budgets is not None:
    try:
        st.session_state.budgets = load_budgets(uploaded_budgets)
        st.sidebar.success("Budgets loaded")
    except Exception as exc:
        st.sidebar.error(str(exc))

st.sidebar.header("Responsible AI")
st.sidebar.info("AI advice uses summarized finance data only. It is educational guidance, not professional financial advice.")
show_prompt_summary = st.sidebar.checkbox("Show AI prompt summary", value=False)

transactions = st.session_state.transactions.copy()
budgets = st.session_state.budgets.copy()
summary = calculate_summary(transactions)
monthly = monthly_cashflow(transactions)
category = expense_by_category(transactions)
months = monthly["month"].tolist()

tab_dashboard, tab_transactions, tab_budget, tab_goal, tab_ai = st.tabs([
    "Dashboard",
    "Transactions",
    "Budget Planner",
    "Savings Goal",
    "AI Advisor",
])

with tab_dashboard:
    st.subheader("Dashboard")
    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Income", format_idr(summary["income"]))
    c2.metric("Expense", format_idr(summary["expense"]))
    c3.metric("Balance", format_idr(summary["balance"]))
    c4.metric("Savings Rate", f"{summary['savings_rate']:.1%}")
    c5.metric("Health Score", f"{summary['health_score']:.0f}/100")

    left, right = st.columns(2)
    with left:
        st.pyplot(expense_category_chart(category))
    with right:
        st.pyplot(monthly_cashflow_chart(monthly))

    st.markdown("### Rule based alerts")
    for item in rule_based_insights(transactions):
        st.write(f"- {item}")

    st.markdown("### Recent transactions")
    recent = recent_transactions(transactions)
    recent["date"] = recent["date"].dt.date
    st.dataframe(recent, use_container_width=True)

with tab_transactions:
    st.subheader("Transactions")
    st.write("Required columns: `date`, `type`, `category`, `description`, `amount`.")

    with st.form("manual_transaction", clear_on_submit=True):
        st.markdown("### Add temporary transaction")
        col1, col2, col3, col4 = st.columns(4)
        entry_type = col1.selectbox("Type", ["expense", "income"])
        entry_amount = col2.number_input("Amount", min_value=0.0, step=10000.0)
        entry_category = col3.text_input("Category", value="food")
        entry_date = col4.date_input("Date", value=date.today())
        entry_description = st.text_input("Description", value="Manual entry")
        submitted = st.form_submit_button("Add to current session")
        if submitted:
            if entry_amount <= 0:
                st.error("Amount must be greater than zero.")
            else:
                new_row = pd.DataFrame([
                    {
                        "date": pd.to_datetime(entry_date),
                        "type": entry_type,
                        "category": entry_category.lower().strip(),
                        "description": entry_description,
                        "amount": float(entry_amount),
                    }
                ])
                st.session_state.transactions = pd.concat([transactions, new_row], ignore_index=True).sort_values("date")
                st.success("Transaction added to current session. It is not saved to disk.")

    display_df = transactions.copy()
    display_df["date"] = display_df["date"].dt.date
    st.dataframe(display_df.sort_values("date", ascending=False), use_container_width=True)
    st.download_button(
        "Download current transactions CSV",
        data=display_df.to_csv(index=False).encode("utf-8"),
        file_name="transactions_export.csv",
        mime="text/csv",
    )

with tab_budget:
    st.subheader("Budget Planner")
    month_options = ["All months average"] + months
    selected_month = st.selectbox("Budget period", month_options)
    budget_table = compare_budget(transactions, budgets, selected_month)
    show_table = budget_table.copy()
    for col in ["monthly_budget", "actual_spending", "difference"]:
        show_table[col] = show_table[col].map(format_idr)
    st.dataframe(show_table, use_container_width=True)

    over_count = int((budget_table["status"] == "over budget").sum())
    st.metric("Over budget categories", over_count)

with tab_goal:
    st.subheader("Savings Goal")
    col1, col2, col3, col4 = st.columns(4)
    goal_name = col1.text_input("Goal name", value="Emergency fund")
    target_amount = col2.number_input("Target amount", min_value=0.0, value=10000000.0, step=500000.0)
    current_saved = col3.number_input("Current saved", min_value=0.0, value=2000000.0, step=500000.0)
    target_months = col4.number_input("Target months", min_value=1, value=6, step=1)

    goal_result = evaluate_savings_goal(transactions, target_amount, current_saved, int(target_months))
    g1, g2, g3 = st.columns(3)
    g1.metric("Required monthly saving", format_idr(goal_result["required_monthly_saving"]))
    g2.metric("Average monthly balance", format_idr(goal_result["average_monthly_balance"]))
    g3.metric("Feasibility", str(goal_result["status"]))

with tab_ai:
    st.subheader("AI Advisor")
    action = st.radio(
        "Choose AI task",
        ["Generate Budget Advice", "Explain Overspending Month", "Create Savings Plan"],
        horizontal=True,
    )

    selected_month_for_ai = None

    if action == "Explain Overspending Month":
        selected_month_for_ai = st.selectbox(
            "Month to explain",
            months,
            index=months.index("2026-02") if "2026-02" in months else 0,
        )

    if st.button("Run AI Advisor"):
        if action == "Generate Budget Advice":
            result = generate_budget_advice(transactions, budgets)
        elif action == "Explain Overspending Month":
            result = explain_overspending_month(transactions, budgets, selected_month_for_ai)
        else:
            result = create_savings_plan(transactions, goal_name, target_amount, current_saved, int(target_months))

        if result.used_model:
            st.success("Generated with Gemini API.")
        else:
            st.info("Using local fallback advice. Add GEMINI_API_KEY to enable Gemini.")
        st.markdown(result.text)
        if show_prompt_summary:
            st.markdown("### Prompt summary sent to AI")
            st.code(result.prompt_summary)
