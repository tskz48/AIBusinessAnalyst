import json
from io import BytesIO
from pathlib import Path
from typing import Literal

import pandas as pd

from fastapi import FastAPI, Body, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware

from langchain.agents import create_agent
from langchain.tools import tool
from langchain_ollama import ChatOllama

from tabulate import tabulate


# ----------------------------------
# Load Dataset
# ----------------------------------


app = FastAPI()
# CORS Middleware (allow frontend to communicate)

active_dataset = None

# Maximum upload size: 10 MB
MAX_FILE_SIZE = 10 * 1024 * 1024

app.add_middleware(
    CORSMiddleware,
     # Change to specific frontend URL in production
    allow_credentials=True,
    allow_origins=[
    "http://localhost:8081",
    "http://192.168.1.133:8081"
],
    allow_methods=["*"],
    allow_headers=["*"],
)


def load_dataset():

   

    if active_dataset is None:
        raise ValueError("No dataset has been uploaded")

    return active_dataset.copy()


def resolve_column(df, candidates):
    """
    Find a matching dataset column using
    case-insensitive column-name comparison.
    """

    column_map = {
        str(col).strip().casefold(): col
        for col in df.columns
    }

    for candidate in candidates:

        match = column_map.get(candidate.strip().casefold())

        if match is not None:
            return match

    return None



@tool
def display_dataset(n_rows: int = 10) -> str:
    """Display the first n rows of the uploaded dataset."""

    df = load_dataset()

    n_rows = max(1, min(n_rows, 20))

    return tabulate(
        df.head(n_rows),
        headers="keys",
        tablefmt="rounded_grid",
        showindex=False,
        floatfmt=".2f"
    )



@tool
def dataset_overview() -> str:
    """Return the dataset structure and key numerical statistics."""

    df = load_dataset()

    return (
        f"Rows: {len(df)}\n"
        f"Columns: {df.columns.tolist()}\n"
        f"Missing values: {df.isnull().sum().sum()}\n"
        f"Numerical means:\n"
        f"{df.mean(numeric_only=True).round(2).to_string()}"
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

    # Identify relevant columns
    region_col = resolve_column(
        df, ["region", "sales region"]
    )

    revenue_col = resolve_column(
        df, ["revenue", "sales", "sales amount"]
    )

    profit_col = resolve_column(
        df, ["profit", "net profit"]
    )

    if any(col is None for col in [region_col, revenue_col, profit_col]):
        return (
            "Unable to identify the required columns. "
            f"Available columns: {df.columns.tolist()}"
        )

    # Select and standardise column names
    df = df[[region_col, revenue_col, profit_col]].copy()

    df.columns = ["region", "revenue", "profit"]

    # Validate numerical columns
    for col in ["revenue", "profit"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    if df[["revenue", "profit"]].isna().any().any():
        return "Cannot calculate reliable KPIs: missing or invalid values."

    # Calculate business KPIs
    total_revenue = df["revenue"].sum()
    total_profit = df["profit"].sum()

    profit_margin = (
        total_profit / total_revenue * 100
        if total_revenue != 0 else None
    )

    # Regional analysis
    regional = df.groupby(
        "region", dropna=False
    )[["revenue", "profit"]].sum()

    regional["profit_margin_pct"] = (
        regional["profit"] /
        regional["revenue"].replace(0, float("nan")) * 100
    )

    margin_display = (
        f"{profit_margin:.2f}%"
        if profit_margin is not None
        else "Undefined"
    )

    return (
        f"Total revenue: {total_revenue:.2f}\n"
        f"Total profit: {total_profit:.2f}\n"
        f"Overall profit margin: {margin_display}\n"
        f"Regional performance:\n"
        f"{regional.round(2).to_string()}"
    )


# ----------------------------------
# Tool 4: Monthly Revenue Trends
# ----------------------------------

@tool
def monthly_revenue_analysis() -> str:
    """Calculate monthly revenue and percentage changes."""

    df = load_dataset()

    # Identify relevant columns
    date_col = resolve_column(
        df, ["date", "order date", "transaction date"]
    )

    revenue_col = resolve_column(
        df, ["revenue", "sales", "sales amount"]
    )

    if date_col is None or revenue_col is None:
        return (
            "Unable to identify date or revenue columns. "
            f"Available columns: {df.columns.tolist()}"
        )

    # Select and standardise columns
    df = df[[date_col, revenue_col]].copy()

    df.columns = ["date", "revenue"]

    # Convert data types
    df["date"] = pd.to_datetime(
        df["date"], errors="coerce"
    )

    df["revenue"] = pd.to_numeric(
        df["revenue"], errors="coerce"
    )

    if df.isna().any().any():
        return "Cannot calculate trends: missing or invalid values."

    # Calculate monthly revenue
    monthly = (
        df.groupby(df["date"].dt.to_period("M"))["revenue"]
        .sum()
        .sort_index()
    )

    # Calculate monthly percentage changes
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




@tool
def aggregate_numeric(
    column: str,
    operation: Literal["sum", "mean", "min", "max"]
) -> str:
    """
    Calculate the sum, mean, minimum or maximum
    of a numerical column in the uploaded dataset.

    Use this tool for numerical aggregation questions.
    """

    df = load_dataset()

    # Identify the requested column
    matched_column = resolve_column(df, [column])

    if matched_column is None:
        return (
            f"Column '{column}' not found. "
            f"Available columns: {df.columns.tolist()}"
        )

    # Convert the column to numeric values
    numeric_values = pd.to_numeric(
        df[matched_column],
        errors="coerce"
    )

    # Detect non-null values that failed conversion
    invalid = (
        df[matched_column].notna()
        & numeric_values.isna()
    )

    if invalid.any():
        return (
            f"Cannot calculate {operation}: "
            f"{int(invalid.sum())} invalid numerical values."
        )


    missing_count = int(numeric_values.isna().sum())

    numeric_values = numeric_values.dropna()

    if numeric_values.empty:
        return "No valid numerical values available."

    # Perform calculation using Pandas
    result = getattr(numeric_values, operation)()

    return json.dumps({
        "column": matched_column,
        "operation": operation,
        "result": float(result),
        "records_used": len(numeric_values),
        "missing_values_excluded": missing_count
    })



@tool
def unique_column_values(column: str) -> str:
    """
    Return the unique values in a dataset column.

    Use this tool when users ask about possible categories,
    distinct values, available regions or unique entries.
    """

    df = load_dataset()

    matched_column = resolve_column(df, [column])

    if matched_column is None:
        return (
            f"Column '{column}' not found. "
            f"Available columns: {df.columns.tolist()}"
        )

    unique_values = sorted(
        df[matched_column].dropna().astype(str).unique().tolist()
    )

    return json.dumps({
        "column": matched_column,
        "unique_count": len(unique_values),
        "unique_values": unique_values[:50],
        "truncated": len(unique_values) > 50
    })


# ----------------------------------
# Initialise Local LLM
# ----------------------------------

llm = ChatOllama(
    model="qwen3:1.7b",
    temperature=0,
    reasoning=False,
    num_predict=256,
    keep_alive="15m"
)


# ----------------------------------
# Create LangChain Agent
# ----------------------------------

agent = create_agent(
    model=llm,

    tools=[
        display_dataset,
        dataset_overview,
        data_quality_analysis,
        business_kpi_analysis,
        monthly_revenue_analysis,
        aggregate_numeric,
        unique_column_values
    ],


system_prompt = """
You are an AI Business Intelligence Analyst.

Analyse uploaded datasets using the available Python tools.

Rules:

1. Always use an appropriate tool for dataset-specific
   questions that require calculations or statistics.

2. Never invent numerical values or business findings.
   Base answers on actual tool outputs.

3. Validate the relevant dataset columns before analysis.

4. Never infer whole-dataset statistics from sample rows.

5. Clearly explain missing or invalid values and
   limitations affecting the analysis.

6. Distinguish factual findings from interpretations.
   Do not infer causation from correlation.

7. If the available tools cannot answer a question,
   explain the limitation rather than guessing.

8. Respond directly and concisely.
"""

)


# ----------------------------------
# Ask the Agent Questions
# ----------------------------------




@app.post("/upload")
async def upload_dataset(file: UploadFile = File(...)):

    global active_dataset

    filename = file.filename or ""
    extension = Path(filename).suffix.lower()

    if extension not in [".csv", ".xlsx", ".xls"]:
        raise HTTPException(
            status_code=400,
            detail="Unsupported file format"
        )

    contents = await file.read(MAX_FILE_SIZE + 1)
    await file.close()

    if len(contents) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail="File exceeds the 10 MB limit"
        )

    try:

        if extension == ".csv":

            df = pd.read_csv(BytesIO(contents))

        elif extension == ".xlsx":

            df = pd.read_excel(
                BytesIO(contents),
                engine="openpyxl"
            )

        else:

            df = pd.read_excel(
                BytesIO(contents),
                engine="xlrd"
            )

    except Exception:
        raise HTTPException(
            status_code=400,
            detail="Unable to read the dataset"
        )

    if df.empty:
        raise HTTPException(
            status_code=400,
            detail="Dataset is empty"
        )

    df.columns = df.columns.map(str)

    if not df.columns.is_unique:
        raise HTTPException(
            status_code=400,
            detail="Dataset column names must be unique"
        )

    # Replace the previously uploaded dataset
    active_dataset = df

    print("\n========== DATASET DEBUG ==========", flush=True)

    print("\nDataset Shape:")
    print(df.shape)

    print("\nDataset Columns:")
    print(df.columns.tolist())

    print("\nFirst 10 Rows:")
    print(df.head(10).to_string(index=False))

    print("\nColumn Data Types:")
    print(df.dtypes.to_string())

    print("\nMissing Values:")
    print(df.isnull().sum().to_string())

    print("\n===================================\n", flush=True)

    return {
        "message": "Dataset uploaded successfully",
        "filename": filename,
        "rows": len(df),
        "columns": df.columns.tolist()
    }


@app.post("/ask")
def ask_agent(question: str = Body(..., embed=True)):

    question = question.strip()

    if not question:
        raise HTTPException(
            status_code=400,
            detail="Question cannot be empty"
        )

    if active_dataset is None:
        raise HTTPException(
            status_code=400,
            detail="Please upload a dataset first"
        )

    response = agent.invoke({
        "messages": [
            {
                "role": "user",
                "content": question
            }
        ]
    })


    for message in response["messages"]:

     if message.type == "ai":

        for call in message.tool_calls:
            print("Tool Called:", call["name"])
            print("Arguments:", call["args"])

     elif message.type == "tool":

        print("Tool Result:", message.content)

    agent_reply = response["messages"][-1].content

    return {
        "answer": agent_reply
    }