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
def dataset_summary() -> str:
    """
    Summarise the uploaded dataset's structure and data quality.

    Use for questions about dataset dimensions, column names,
    data types, missing values, duplicates and date ranges.
    """

    df = load_dataset()

    summary = [
        f"Total rows: {len(df)}",
        f"Total columns: {len(df.columns)}",
        f"Columns: {df.columns.tolist()}",
        f"Data types:\n{df.dtypes.to_string()}",
        f"Missing values: {int(df.isna().sum().sum())}",
        f"Duplicate rows: {int(df.duplicated().sum())}"
    ]

    # Missing values by column
    missing = df.isna().sum()
    missing = missing[missing > 0]

    if not missing.empty:
        summary.append(
            f"Missing values by column:\n{missing.to_string()}"
        )

    # Date statistics
    date_df = df.select_dtypes(
        include=["datetime", "datetimetz"]
    )

    if not date_df.empty:

        summary.append("Date ranges:")

        for col in date_df.columns:

            valid_dates = date_df[col].dropna()

            if not valid_dates.empty:

                summary.append(
                    f"{col}: "
                    f"{valid_dates.min()} to {valid_dates.max()}"
                )

    return "\n\n".join(summary)


@tool
def aggregate_numeric(
    column: str,
    operation: Literal["sum", "mean", "min", "max"]
) -> str:
    """
    Calculate a numerical statistic across the ENTIRE dataset.

    Use only when the user requests an overall calculation
    without filtering by state, region, customer or category.

    For calculations restricted to particular groups,
    use grouped_analysis instead.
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


    if matched_column.strip().casefold() == "quantity":
      unit = "units"
    elif matched_column.strip().casefold() in ["sales", "revenue", "profit"]:
        unit = '$'

    return json.dumps({
        "column": matched_column,
        "operation": operation,
        "result": float(result),
         "unit": unit,
        "records_used": len(numeric_values),
        "missing_values_excluded": missing_count
    })



@tool
def categorical_summary(column: str) -> str:
    """
    Return distinct values and their frequencies
    for a dataset column.

    Use for questions about possible categories,
    regions, segments and categorical distributions.
    """

    df = load_dataset()

    matched_column = resolve_column(df, [column])

    if matched_column is None:
        return (
            f"Column '{column}' not found. "
            f"Available columns: {df.columns.tolist()}"
        )

    values = df[matched_column].astype("string")

    all_counts = values.value_counts()

    counts = all_counts.head(20)

    return (
        f"Column: {matched_column}\n"
        f"Unique values: {values.nunique()}\n"
        f"Missing values: {values.isna().sum()}\n"
        f"Top values and frequencies:\n"
        f"{counts.to_string()}"
    )


@tool
def grouped_analysis(
    group_column: str,
    value_column: str,
    operation: Literal["sum", "mean", "min", "max"] = "sum"
) -> str:
    """
    Calculate numerical statistics for groups or categories.
    
    """

    df = load_dataset()

    group_col = resolve_column(df, [group_column])
    value_col = resolve_column(df, [value_column])

    if group_col is None or value_col is None:
        return (
            "Unable to identify the requested columns. "
            f"Available columns: {df.columns.tolist()}"
        )

    numeric_values = pd.to_numeric(
        df[value_col],
        errors="coerce"
    )

    invalid = (
        df[value_col].notna()
        & numeric_values.isna()
    )

    if invalid.any():
        return (
            f"Cannot perform analysis: "
            f"{int(invalid.sum())} invalid numerical values."
        )

    grouped_df = pd.DataFrame({
        "group": df[group_col],
        "value": numeric_values
    })

    result = (
        grouped_df.groupby("group", dropna=False)["value"]
        .agg(operation)
        .sort_values(ascending=False)
    )

    return (
        f"Grouped by: {group_col}\n"
        f"Numerical column: {value_col}\n"
        f"Operation: {operation}\n"
        f"Missing numerical values excluded: "
        f"{int(numeric_values.isna().sum())}\n"
        f"Total groups: {len(result)}\n"
        f"Top 20 groups:\n"
        f"{result.head(20).round(2).to_string()}"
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
        dataset_summary,
        categorical_summary,
        grouped_analysis,
      
        aggregate_numeric,
       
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

9. Always distinguish monetary values from quantities,
   percentages, counts and other numerical measurements.

10. When reporting quantities, use units rather than currency.

11. Never assign a currency symbol unless the dataset
    explicitly identifies the currency.

12. When a user requests a calculation involving a specific
state, region, customer, product or category, use
grouped_analysis rather than aggregate_numeric.

13. Never use whole-dataset aggregation results to answer
questions requiring filtered calculations.

14. Only describe filters that were actually applied
by the executed Python tool.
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

    df = load_dataset()
    schema = "\n".join(
    f"{col}: {dtype}"
    for col, dtype in df.dtypes.items()
)


    response = agent.invoke({
        "messages": [
            {
                "role": "user",
                "content": (
                  f"Available dataset columns:\n{schema}\n\n"
                 f"User question: {question}"
                )
                
              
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