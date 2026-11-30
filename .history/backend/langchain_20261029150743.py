import pandas as pd

from langchain.agents import create_agent
from langchain.tools import tool
from langchain_ollama import ChatOllama


# Initialise Qwen
llm = ChatOllama(
    model="qwen3:0.6b",
    temperature=0
)


# Define a tool
@tool
def analyse_dataset(file_path: str) -> str:
    """Analyse a CSV dataset and return its statistical summary."""

    df = pd.read_csv(file_path)

    return (
        f"Dataset shape: {df.shape}\n"
        f"Columns: {df.columns.tolist()}\n"
        f"Statistics:\n{df.describe().to_string()}"
    )


# Create the agent
agent = create_agent(
    model=llm,
    tools=[analyse_dataset],
    system_prompt=(
        "You are an AI data scientist. "
        "Use the available tools to analyse datasets "
        "and explain the results clearly."
    )
)


# Invoke the agent
response = agent.invoke({
    "messages": [
        {
            "role": "user",
            "content": "Analyse the dataset located at data.csv"
        }
    ]
})

print(response["messages"][-1].content)