import pandas as pd
from pathlib import Path

from langchain.agents import create_agent
from langchain.tools import tool
from langchain_ollama import ChatOllama


# ----------------------------------
# Load Dataset
# ----------------------------------

DATA_FILE = Path(__file__).resolve().parent / "data.csv"


def load_dataset():
    return pd.read_csv(DATA_FILE)


# ----------------------------------
# Tool 1: Dataset Overview
# ----------------------------------

@tool
def dataset_overview() -> str:
    """Return the dataset structure, columns and numerical statistics."""

    df = load_dataset()

    return (
        f"Number of rows: {df.shape[0]}\n"
        f"Number of columns: {df.shape[1]}\n"
        f"Columns: {df.columns.tolist()}\n"
        f"Data types:\n{df.dtypes.to_string()}\n"
        f"Statistics:\n{df.describe().to_string()}"
    )


# ----------------------------------
# Tool 2: Data Quality
# ----------------------------------

@tool
def data_quality_analysis() -> str:
    """Identify missing values, duplicate records and data quality issues."""

    df = load_dataset()

    missing = df.isnull().sum()
    duplicates = df.duplicated().sum()

    return (
        f"Missing values by column:\n{missing.to_string()}\n"
        f"Duplicate records: {duplicates}\n"
        f"Total records: {len(df)}"
    )


# ----------------------------------
# Tool 3: Business KPI Analysis
# ----------------------------------

@tool
def business_kpi_analysis() -> str:
    """Calculate total revenue, profit, profit margin and regional KPIs."""

    df = load_dataset()

    required = {"region", "revenue", "profit"}

    if not required.issubset(df.columns):
        return "Required columns: region, revenue, profit."

    for col in ["revenue", "profit"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    if df[["revenue", "profit"]].isna().any().any():
        return "Cannot calculate reliable KPIs: missing or invalid values."

    total_revenue = df["revenue"].sum()
    total_profit = df["profit"].sum()

    profit_margin = (
        total_profit / total_revenue * 100
        if total_revenue != 0 else None
    )

    regional = df.groupby(
        "region", dropna=False
    )[["revenue", "profit"]].sum()

    regional["profit_margin_pct"] = (
        regional["profit"] /
        regional["revenue"].replace(0, float("nan")) * 100
    )

    return (
        f"Total revenue: {total_revenue:.2f}\n"
        f"Total profit: {total_profit:.2f}\n"
        f"Overall profit margin: {profit_margin}\n"
        f"Regional performance:\n"
        f"{regional.round(2).to_string()}"
    )


# ----------------------------------
# Tool 4: Monthly Revenue Trends
# ----------------------------------

@tool
def monthly_revenue_analysis() -> str:
    """Calculate monthly revenue and changes from the previous observed month."""

    df = load_dataset()

    if not {"date", "revenue"}.issubset(df.columns):
        return "Required columns: date, revenue."

    df["date"] = pd.to_datetime(
        df["date"], errors="coerce"
    )

    df["revenue"] = pd.to_numeric(
        df["revenue"], errors="coerce"
    )

    if df[["date", "revenue"]].isna().any().any():
        return "Cannot calculate trends: missing or invalid dates/revenue."

    df["month"] = df["date"].dt.strftime("%Y-%m")

    monthly = (
        df.groupby("month")["revenue"]
        .sum()
        .sort_index()
    )

    result = pd.DataFrame({
        "revenue": monthly,
        "change_pct": monthly.pct_change(
            fill_method=None
        ) * 100
    })

    return (
        "Monthly revenue and percentage change "
        "from the previous observed month:\n"
        f"{result.round(2).to_string()}"
    )


# ----------------------------------
# Initialise Local LLM
# ----------------------------------

llm = ChatOllama(
    model="qwen3:1.7b",
    temperature=0,
    reasoning=False
    num_predict=25
)


# ----------------------------------
# Create LangChain Agent
# ----------------------------------

agent = create_agent(
    model=llm,

    tools=[
        dataset_overview,
        data_quality_analysis,
        business_kpi_analysis,
        monthly_revenue_analysis
    ],

    system_prompt="""
    You are an AI Business Intelligence Analyst.

    Your responsibility is to help businesses understand
    their datasets and make evidence-based decisions.

    Use the available Python tools to perform calculations.

    When answering business questions:

    1. Select the relevant tools.
    2. Explain the numerical results accurately.
    3. Identify important business trends.
    4. Highlight potential performance issues.
    5. Provide practical recommendations.

    Never invent statistics or claim that correlation
    establishes causation.

    If data is insufficient, explain the limitations.

    Structure your response using:
    - Business Overview
    - Key Findings
    - Potential Issues
    - Recommendations
    """
)


# ----------------------------------
# Ask the Agent Questions
# ----------------------------------

while True:

    user_input = input("\nEnter your business question: ")

    if user_input.lower() in ["exit", "quit"]:
        break

    response = agent.invoke({
        "messages": [
            {
                "role": "user",
                "content": user_input
            }
        ]
    })

    print("\nAI Business Analyst:\n")
    print(response["messages"][-1].content)