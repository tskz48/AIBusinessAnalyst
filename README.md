# AgentFlowAI — AI Business Analyst

AgentFlowAI is a full-stack AI-powered business intelligence application that enables users to upload structured datasets and interact with their data through natural language. The application combines a React Native frontend, a FastAPI backend and a LangChain agent powered by a locally hosted Qwen3 large language model (LLM).

Rather than relying solely on the LLM to perform calculations, AgentFlowAI uses dedicated Python tools to analyse datasets and generate data-driven responses. The project aims to make business data analysis more accessible and support evidence-based decision-making.

## Features

- **Natural language interaction:** Ask business-related questions through a conversational interface.
- **Dataset uploads:** Upload CSV, XLSX and XLS files up to 10 MiB (10,485,760 bytes).
- **Dataset profiling:** Inspect dataset dimensions, column names, data types and recognised datetime ranges.
- **Data quality analysis:** Identify missing values, missing values by column and duplicate rows.
- **Categorical analysis:** Identify unique values and the most frequent entries within a selected column.
- **Grouped analysis:** Calculate sums, means, minimums and maximums across categories such as products, regions and cities.
- **Local LLM inference:** Run Qwen3 through Ollama without requiring an external LLM API key.
- **Tool-based calculations:** Use Pandas for numerical analysis, reducing reliance on the LLM for arithmetic.
- **File validation:** Reject unsupported, oversized, unreadable or empty datasets.

Dedicated profit margin analysis is a proposed extension, not part of the currently published backend.

## Technology Stack

| Component | Technologies |
| --- | --- |
| Frontend | React Native, Expo, React Native Web |
| Backend | Python, FastAPI, Uvicorn |
| Agentic framework | LangChain |
| Large language model | Qwen3 4B Instruct |
| Local model inference | Ollama, `langchain-ollama` |
| Data analysis | Pandas |
| Excel processing | openpyxl, xlrd |
| API communication | RESTful APIs, Axios, JSON, multipart file uploads |

## Project Structure

```text
AIBusinessAnalyst/
├── backend/
│   └── main.py
├── frontend/
│   └── package.json
├── .gitignore
└── README.md
```

The tree highlights key files rather than listing every repository entry.

## System Architecture

```mermaid
flowchart TD
    U[User] --> F[React Native / Expo frontend]
    F -->|Upload dataset| B[FastAPI backend]
    F -->|Ask question| B
    B --> D[Active dataset in memory]
    B --> A[LangChain agent]
    A <-->|Model inference and tool calls| L[Qwen3 via Ollama]
    A --> T[Python analysis tools]
    D --> T
    T -->|Computed results| A
    A -->|Natural language answer| B
    B -->|JSON response| F
    F --> U
```

The application follows a tool-calling architecture:

1. A user uploads a dataset through the frontend.
2. FastAPI validates the file, loads it into a Pandas DataFrame and stores it in memory.
3. The user submits a natural language question.
4. The LangChain agent receives the question and the dataset schema.
5. Qwen3 selects the relevant analysis tool and its arguments.
6. The Python tool performs the calculation and returns the results to the agent.
7. The agent generates a natural language response, which is returned to the frontend.

## Available Analytical Tools

| Tool | Functionality |
| --- | --- |
| `dataset_summary` | Summarises the dataset structure, missing values, duplicate rows and recognised datetime ranges. |
| `categorical_summary` | Reports unique value counts, missing values and the 20 most frequent values in a column. |
| `grouped_analysis` | Groups records by a category and calculates the sum, mean, minimum or maximum of a numerical column. Returns the top 20 groups in descending order. |

Column matching is case-insensitive and ignores leading and trailing whitespace. Numerical tools validate convertible values before performing calculations.

### Optional extension: Profit margin analysis

The proposed `profit_margin_analysis` tool can be added and registered with the LangChain agent to support overall, grouped and specific-group profitability analysis.

When `Sales` represents revenue, profit margin is calculated as:

```text
Profit margin (%) = (Total profit / Total sales) × 100
```

Grouped profit margins use the ratio of aggregated profit to aggregated sales, rather than the average of individual profit margins. A zero total sales value makes the margin undefined.

## Getting Started

### Prerequisites

Install the following on your local machine:

- [Python](https://www.python.org/downloads/) 3.10 or later (use a version compatible with the project's dependencies)
- [Node.js](https://nodejs.org/) and npm
- [Ollama](https://ollama.com/download)
- [Git](https://git-scm.com/)
- Expo Go (optional, for testing on a compatible mobile device)

### 1. Clone the repository

Clone the repository and navigate to the project root:

```bash
git clone https://github.com/tskz48/AIBusinessAnalyst.git
cd AIBusinessAnalyst
```


### 2. Set up the Python backend

From the project root:

```bash
cd backend
python3 -m venv venv
```

Activate the virtual environment on macOS or Linux:

```bash
source venv/bin/activate
```

On Windows PowerShell:

```powershell
.\venv\Scripts\Activate.ps1
```

Install the dependencies used by `backend/main.py`:

```bash
python -m pip install fastapi uvicorn python-multipart pandas langchain langchain-ollama openpyxl xlrd tabulate
```

A pinned `backend/requirements.txt` can be added to make future installations reproducible.

### 3. Set up Ollama

Ensure Ollama is running. If it is not already running as a desktop app or background service, start it in a separate terminal:

```bash
ollama serve
```

Download the Qwen3 model in another terminal:

```bash
ollama pull qwen3:4b-instruct
```

The model identifier must match the `ChatOllama` configuration in `backend/main.py`. See the [Ollama model page](https://ollama.com/library/qwen3:4b-instruct) for model information.

### 4. Start the FastAPI backend

From the `backend` directory, with the virtual environment activated:

```bash
python -m uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

The backend is available at `http://localhost:8000`.

Interactive API documentation is available at `http://localhost:8000/docs`.

### 5. Set up and start the frontend

Open a separate terminal. From the repository root, navigate to the `frontend/` directory:

```bash
cd frontend
npm install
npm run web
```

The application normally runs at `http://localhost:8081`. Follow the URL printed by Expo if a different port is selected.

Ensure the frontend's API base URL points to `http://localhost:8000`, and that the frontend origin is included in the FastAPI CORS configuration.

For testing on a physical mobile device, start Uvicorn with `--host 0.0.0.0` instead of `--host 127.0.0.1`, configure the frontend to use the computer's current LAN IP address and port 8000, and run `npx expo start`. Both devices must be on a network that allows the connection. Update the CORS origins as needed for browser-based access. Only expose the development server on a trusted network.

## Using the Application

1. Start Ollama, the FastAPI backend and the Expo frontend.
2. Upload a supported dataset through the application.
3. Enter a natural language question in the chat interface.
4. Review the generated analytical response.
5. Upload another dataset when you want to analyse different data.

### Example Questions

The questions below assume a dataset with columns such as `Product Name`, `Category`, `Region`, `City`, `Sales` and `Profit`.

| Analysis | Example question |
| --- | --- |
| Dataset overview | How many rows and columns are in the dataset? |
| Data quality | Are there any missing values or duplicate records? |
| Categorical analysis | What are the most frequently occurring product categories? |
| Revenue analysis | Which products generate the highest total sales? |
| Profit analysis | What is the total profit for each region? |
| Regional performance | Which cities generate the highest total profit? |
| Average sales | What are the average sales per product category? |
| Profit margin (optional extension) | Which product categories have the highest profit margins? |

The supported questions depend on the uploaded dataset's actual columns and the available tools.

## API Endpoints

| Method | Endpoint | Description |
| --- | --- | --- |
| `POST` | `/upload` | Upload and validate a dataset, replacing the previous active dataset. |
| `POST` | `/ask` | Submit a natural language question about the active dataset. |
| `GET` | `/docs` | Access FastAPI's interactive API documentation. |

### Upload a dataset

```bash
curl -X POST http://localhost:8000/upload \
  -F "file=@path/to/dataset.csv"
```

Example response (illustrative):

```json
{
  "message": "Dataset uploaded successfully",
  "filename": "dataset.csv",
  "rows": 1000,
  "columns": ["Region", "Sales", "Profit"]
}
```

### Ask a question

```bash
curl -X POST http://localhost:8000/ask \
  -H "Content-Type: application/json" \
  -d '{"question": "What is the total profit for each region?"}'
```

Example response structure:

```json
{
  "answer": "The total profit for each region is ..."
}
```

## Data Handling and Current Limitations

- The backend maintains one active dataset in process memory. Uploading another file replaces it, and restarting the backend clears it.
- The active dataset is shared by requests handled by the same backend process. The application does not currently provide authenticated, isolated user sessions and is intended for local, single-user use.
- The current backend processes uploaded datasets in memory and does not require a database. However, it prints sample rows, schema information and tool results to the terminal for debugging. Do not use sensitive datasets without addressing these logs and implementing appropriate access controls.
- Grouped and categorical analysis outputs are limited to 20 results. Date range summaries require columns that Pandas has recognised as datetime types.
- The current `/ask` endpoint submits each question independently; persistent conversational context is not implemented in the supplied backend.
- Tool-based computation helps improve numerical reliability, but the LLM can still choose an inappropriate tool, misinterpret results or omit information. Important analytical outputs should be independently validated.

## Future Enhancements

- Add dedicated profitability metrics and more flexible filtering across multiple columns.
- Implement time-series analysis and business performance forecasting.
- Add visualisations for key performance indicators and analytical results.
- Introduce conversation history for contextual follow-up questions.
- Implement isolated dataset sessions and authentication for multi-user access.
- Develop automated tests to verify analytical calculations and tool selection.
- Introduce CI/CD workflows for automated testing and deployment.

## License

No project licence is currently included in the published repository. Third-party dependencies and model weights remain subject to their respective licences.

