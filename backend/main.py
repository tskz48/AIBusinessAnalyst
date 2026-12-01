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
def categorical_summary(column: str) -> str:
    """
    Retrieve unique values and their frequencies
    from a dataset column.

    Use when users ask for lists of names, products,
    categories, locations or other distinct values.
    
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
Calculate numerical statistics grouped by a category.

Use for questions about specific groups. For example, cities, regions or states.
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



@tool
def profit_margin_analysis(
    profit_column: str = "Profit",
    sales_column: str = "Sales",
    group_column: str | None = None,
    group_value: str | None = None,
    margin_filter: Literal["all", "negative", "positive"] = "all",
    ascending: bool = False
) -> str:
    """
    Calculate overall or grouped profit margins as percentages.

    Use for questions involving profit margins, profitability
    by category, region, product or specific locations.

    group_column: Column used to group or filter the dataset.
    group_value: Specific group to analyse, such as New York.
    margin_filter: Filter groups by positive or negative margins.
    ascending: True to rank from lowest to highest profit margin.
    """

    df = load_dataset()

    profit_col = resolve_column(df, [profit_column])
    sales_col = resolve_column(df, [sales_column])

    if profit_col is None or sales_col is None:
        return (
            "Unable to identify profit or sales columns. "
            f"Available columns: {df.columns.tolist()}"
        )

    group_col = None

    # Validate grouping column
    if group_column is not None:

        group_col = resolve_column(df, [group_column])

        if group_col is None:
            return (
                f"Column '{group_column}' not found. "
                f"Available columns: {df.columns.tolist()}"
            )

    # Filter for a specific group
    if group_value is not None:

        if group_col is None:
            return "A group column is required for filtering."

        df = df[
            df[group_col].astype("string").str.strip().str.casefold()
            == group_value.strip().casefold()
        ].copy()

        if df.empty:
            return f"No records found for '{group_value}'."

    # Convert columns to numerical values
    profit = pd.to_numeric(df[profit_col], errors="coerce")
    sales = pd.to_numeric(df[sales_col], errors="coerce")

    # Validate numerical values
    invalid = (
        (df[profit_col].notna() & profit.isna())
        | (df[sales_col].notna() & sales.isna())
    )

    if invalid.any():
        return (
            f"Cannot calculate profit margin: "
            f"{int(invalid.sum())} rows contain invalid numerical values."
        )

    analysis_df = pd.DataFrame({
        "Profit": profit,
        "Sales": sales
    })

    if group_col is not None:
        analysis_df["Group"] = df[group_col]

    # Exclude rows with missing profit or sales
    missing = int(
        analysis_df[["Profit", "Sales"]]
        .isna().any(axis=1).sum()
    )

    analysis_df = analysis_df.dropna(
        subset=["Profit", "Sales"]
    )

    if analysis_df.empty:
        return "No valid profit and sales records available."

    # Calculate overall or specific-group profit margin
    if group_col is None or group_value is not None:

        total_profit = analysis_df["Profit"].sum()
        total_sales = analysis_df["Sales"].sum()

        if total_sales == 0:
            return "Profit margin is undefined because total sales are zero."

        profit_margin = (total_profit / total_sales) * 100

        return (
            f"Group: {group_value or 'Entire dataset'}\n"
            f"Total profit: {total_profit:.2f}\n"
            f"Total sales: {total_sales:.2f}\n"
            f"Profit margin: {profit_margin:.2f}%\n"
            f"Rows excluded due to missing values: {missing}"
        )

    # Calculate profit margin for each group
    result = (
        analysis_df.groupby("Group", dropna=False)[["Profit", "Sales"]]
        .sum()
    )

    result["Profit Margin (%)"] = (
        result["Profit"]
        / result["Sales"].where(result["Sales"] != 0)
    ) * 100

    undefined = int(result["Profit Margin (%)"].isna().sum())

    # Filter positive or negative profit margins
    if margin_filter == "negative":
        result = result[result["Profit Margin (%)"] < 0]

    elif margin_filter == "positive":
        result = result[result["Profit Margin (%)"] > 0]

    # Rank groups by profit margin
    result = result.sort_values(
        by="Profit Margin (%)",
        ascending=ascending
    )

    return (
        f"Grouped by: {group_col}\n"
        f"Profit column: {profit_col}\n"
        f"Sales column: {sales_col}\n"
        f"Rows excluded due to missing values: {missing}\n"
        f"Groups with undefined profit margins: {undefined}\n"
        f"Margin filter: {margin_filter}\n"
        f"Matching groups: {len(result)}\n"
        f"First 20 matching groups:\n"
        f"{result.head(20).round(2).to_string()}"
    )


# ----------------------------------
# Initialise Local LLM
# ----------------------------------

llm = ChatOllama(
    model="qwen3:4b-instruct",
    temperature=0,
    num_predict=1024,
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
       
    ],


system_prompt = """
You are an AI Business Intelligence Analyst.

Analyse uploaded datasets using the available Python tools.

Rules:

1. Always use the appropriate tools for dataset-specific
   questions. Never invent results or calculations.

2. Validate column names and use only data returned
   by the tools.

3. Use grouped_analysis for questions involving specific
   groups, categories or filtered calculations.

4. Never report whole-dataset statistics as results
   for a specific group.

5. Accurately explain the columns, filters and operations
   used in calculations.

6. Distinguish monetary values, quantities and percentages.
   Never assume a currency without supporting information.

7. Explain missing values, unsupported calculations and
   limitations when relevant. Keep responses concise.

8. When presenting a dataset summary, include every
   section returned by dataset_summary without omissions.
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