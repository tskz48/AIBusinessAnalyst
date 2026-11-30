import pandas as pd
from pathlib import Path

from langchain.agents import create_agent
from langchain.tools import tool
from langchain_ollama import ChatOllama
from tabulate import tabulate

from fastapi import Query, FastAPI, Body, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from io import BytesIO
import json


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

        match = column_map.get(candidate.casefold())

        if match is not None:
            return match

    return None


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

    region_col = resolve_column(
    df,
    ["region", "sales region"]
)

    revenue_col = resolve_column(
    df,
    ["revenue", "sales", "sales amount"]
)

    profit_col = resolve_column(
    df,
    ["profit", "net profit"]
)

    if not all([region_col, revenue_col, profit_col]):

     return (
        "Unable to identify the required columns. "
        f"Available columns: {df.columns.tolist()}"
    )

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
        monthly_revenue_analysis
    ],

    system_prompt= """
    You are an AI Business Intelligence Analyst.

    Use the appropriate Python tools to analyse business data.

    When users request to view the dataset, use display_dataset.

    Answer questions directly and accurately.
    Only provide information relevant to the user's question.

    Never invent statistics.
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

    agent_reply = response["messages"][-1].content

    return {
        "answer": agent_reply
    }