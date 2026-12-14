# InsightAI — AI-Powered Business Analytics Agent

InsightAI is an interactive, dataset-driven analytics application that combines natural-language querying, deterministic Python analytics, data quality assessment, visualization and user-controlled data cleaning in a single workspace.

Built with Streamlit, LangChain, LangGraph and Groq, the application enables users to explore CSV and Excel datasets without writing analytical code for every question.

## Live Demo

**Deployment status:** Successfully deployed on Streamlit Community Cloud.

**Live application:** [Launch InsightAI](https://insightai-business-analytics-agent-m5nkcmfpbhyediczeyrrst.streamlit.app/)

## Problem Statement

Business users often need to inspect unfamiliar datasets, identify quality issues and answer analytical questions without repeatedly writing Python or SQL queries. InsightAI brings these activities together through an accessible interface, while using pandas-based tools to calculate results rather than relying solely on language-model-generated numbers.

## Project Objectives

- Enable natural-language exploration of uploaded datasets.
- Ground analytical answers in calculations performed by dedicated tools.
- Identify missing values, whitespace-only cells and duplicate records.
- Provide interactive charts and descriptive statistics.
- Support controlled data cleaning, export and restoration of original data.
- Maintain recent conversational context while limiting unnecessary API usage.

## Key Features

| Feature | Description |
| --- | --- |
| AI analytics assistant | Ask questions about frequencies, averages, rankings, grouped metrics and relationships. |
| Dataset upload | Explore CSV and XLSX files through the Streamlit workspace. |
| Dataset overview | View record count, column count, missing cells and duplicate rows. |
| Data preview | Inspect uploaded or cleaned data. |
| Data quality | Detect nulls, blank strings and duplicate rows. |
| Statistics | Explore descriptive summaries of dataset columns. |
| Interactive visualizations | Select chart types and columns without consuming AI tokens. |
| Data cleaning | Apply supported cleaning operations explicitly and inspect the updated dataset. |
| Dataset export | Download cleaned data as CSV. |
| Original data restoration | Return to the original uploaded dataset. |
| Conversational context | Ask follow-up questions using recent dialogue. |
| Custom interface | Dark green theme with contrasting chart colors. |

## System Architecture

```mermaid
flowchart TD
    U[User] --> S[Streamlit interface]
    S --> D[Uploaded dataset / active DataFrame]
    S --> A[LangChain agent]
    A --> G[Groq LLM]
    G --> A
    A --> T[Analytical tools]
    T --> D
    T --> A
    A --> S
    D --> V[Statistics and Plotly charts]
    D --> C[Data cleaning and CSV export]
    C --> D
    V --> S
```

The language model interprets the question and selects analytical tools. Those tools calculate results using the active pandas DataFrame. The agent uses the returned results to formulate a natural-language response. LangChain's agent runtime uses LangGraph for orchestration. Visualizations and cleaning operate locally on the dataset and do not require language-model calls.

## Technology Stack

| Technology | Role |
| --- | --- |
| Python 3.13.5 | Local development runtime |
| Streamlit | Web application, widgets and session state |
| LangChain | Agent creation, tool integration and middleware |
| LangGraph | Agent execution and orchestration |
| Groq / `openai/gpt-oss-20b` | Language-model inference |
| pandas | Data manipulation and analytical calculations |
| NumPy | Numerical processing |
| Plotly | Interactive visualizations |
| openpyxl | XLSX support |
| python-dotenv | Local environment variable loading |
| Git / GitHub | Version control and portfolio distribution |

## Repository Structure

```text
AI-BUSINESS-ANALYTICS-AGENT/
├── .streamlit/
│   └── config.toml
├── app.py
├── agent.py
├── tools.py
├── requirements.txt
├── .gitignore
└── README.md
```

Local-only files such as `.env`, `env/`, `.vscode/`, `__pycache__/` and `.streamlit/secrets.toml` are excluded from version control.

## File Documentation

### `app.py` — Application and workspace

The main Streamlit entry point. It handles dataset upload, session state, dataset overview, AI chat, data preview, quality reports, descriptive statistics, interactive charts, cleaning, CSV export and original dataset restoration. It connects the active dataset to the analytical agent and presents errors to the user.

### `agent.py` — AI orchestration

Configures the Groq language model and builds a dataset-specific LangChain agent with analytical tools and a system prompt. The prompt directs the model to use tools for calculations, avoid invented values, respect column names and explain limitations. The agent retains bounded recent dialogue rather than replaying all historical tool outputs, handles tool exceptions and checks for empty final responses. Execution limits help constrain repeated tool calls.

### `tools.py` — Analytical computation

Contains dataset-specific analytical functions exposed to the agent as tools. These functions use pandas to calculate statistics, inspect quality, filter records, aggregate values, compare groups, count categories and evaluate correlations. Compact tool outputs help reduce unnecessary API token consumption.

### `requirements.txt` — Dependencies

Lists the pinned package versions from the locally tested environment. Install these dependencies before launching the application. Cloud installation compatibility must still be verified during deployment.

### `.streamlit/config.toml` — Interface configuration

Defines the custom dark green Streamlit theme, including background, accent and text colors. Chart colors are configured in the application to contrast with the theme.

### `.gitignore` — Repository hygiene

Excludes local credentials, virtual environments, Python caches, editor settings and Streamlit secrets from new Git tracking. It does not remove previously tracked secrets; verify staged files before publishing.

### `README.md` — Project documentation

Describes the application, architecture, setup, usage, validation, limitations and deployment instructions.

## Analytical Tools

| Tool | Purpose |
| --- | --- |
| `get_data_info` | Inspect dataset dimensions and schema. |
| `check_data_quality` | Identify missing values and duplicate records. |
| `get_summary_statistics` | Generate descriptive statistics. |
| `filter_data` | Find records matching a specified condition. |
| `aggregate_data` | Calculate metrics such as sum, mean and count. |
| `group_by_analysis` | Compare aggregated metrics across groups. |
| `sort_data` | Rank records by selected values. |
| `correlation_analysis` | Calculate Pearson correlations between numerical variables. |
| `value_counts` | Calculate category frequencies and percentages. |
| `crosstab_analysis` | Compare categorical outcomes and calculate group-specific rates. |

## Interactive Visualizations

| Chart | Analytical purpose |
| --- | --- |
| Category distribution | Compare record frequencies across categories. |
| Donut chart | Examine category proportions. |
| Grouped analysis | Compare aggregated numerical metrics across groups. |
| Histogram | Explore numerical distributions. |
| Scatter plot | Examine relationships between two numerical variables. |
| Box plot | Inspect quartiles, spread and potential outliers. |
| Correlation heatmap | Compare Pearson correlation coefficients. |
| Missing values chart | Identify columns affected by missing data. |

Charts are generated using Plotly and the active dataset. Missing or invalid numerical values may be excluded where necessary; duplicate records are retained unless explicitly removed through cleaning.

## Data Cleaning Workflow

1. Upload a dataset and inspect its quality report.
2. Open the Data Cleaning tab and select the appropriate available cleaning operations.
3. Apply the changes and inspect the updated record and missing-value counts.
4. Analyze the cleaned dataset using the AI assistant or visualizations.
5. Download the cleaned CSV or restore the original uploaded data.

Cleaning decisions remain user-controlled. Removing duplicates or filling missing values may change analytical results and should be appropriate for the business context.

## Local Installation

### Prerequisites

- Python 3.13 (local testing used Python 3.13.5)
- Git, if cloning the repository
- A Groq API key

Open a terminal in the project directory and create a virtual environment if one does not already exist:

```powershell
python -m venv env
.\env\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pip check
```

On macOS/Linux, activate the environment with `source env/bin/activate` instead.

### Configure the API key

Create a `.env` file in the project root:

```dotenv
GROQ_API_KEY=your_groq_api_key_here
```

Obtain a key from the [Groq Console](https://console.groq.com/keys). Never commit the actual key or the `.env` file.

### Launch the application

```bash
python -m streamlit run app.py
```

Open the local URL displayed in the terminal, typically `http://localhost:8501`.

## How to Use InsightAI

1. Upload a CSV or XLSX dataset from the sidebar.
2. Review the dataset overview and Data Preview tab.
3. Inspect Data Quality and Statistics.
4. Ask natural-language questions in the AI Assistant tab.
5. Explore charts in Visualizations.
6. Use Data Cleaning if required, then download the cleaned CSV.
7. Clear the conversation when starting a new analytical topic.

### Example Questions

- How many records and columns are in this dataset?
- Are there missing values or duplicate rows?
- Which contract type has the highest churn rate?
- How many customers have churned and what percentage is that?
- Which payment method is most commonly used?
- Which region generates the highest total sales?
- Which numerical variables have the strongest correlation?

Questions must be relevant to the uploaded dataset.

## Testing and Validation

Manual local testing was performed using the Telco Customer Churn dataset and a synthetic sales dataset.

### Telco Customer Churn

| Test | Observed result |
| --- | --- |
| Dataset dimensions | 7,043 records, 21 columns |
| Missing values | 11 whitespace-only `TotalCharges` cells |
| Duplicate rows | 0 |
| Churn count and rate | 1,869 customers; 26.54% |
| Highest contract churn rate | Month-to-month; 42.71% |
| Average monthly charge | 64.76 |
| Most common payment method | Electronic check; 2,365 customers |
| Follow-up question | Successfully referenced the previous payment method |

### Synthetic Sales Dataset

| Test | Observed result |
| --- | --- |
| Original dataset | 503 records, 6 columns |
| Original missing cells | 8 |
| Original duplicate rows | 3 |
| Original total sales | 964,400 |
| Highest original regional sales | West; 250,250 |
| Cleaned dataset | 500 records, 0 missing cells, 0 duplicate rows |
| Cleaned CSV export | 500 records confirmed |
| Original restoration | Original missing values and duplicates restored |
| Visualization tests | All eight chart types rendered during manual testing |

These are observed manual test results, not a comprehensive automated test suite or a guarantee of correctness for every dataset. Local dependency verification returned `No broken requirements found.` Occasional Groq rate limits were encountered; a later retry succeeded.

## Screenshots

Screenshots can be added after deployment. Suggested files and Markdown references are provided below as comments so the README does not display broken images.

<!--
![Dataset overview and AI assistant](screenshots/ai-assistant.png)
![Interactive visualizations](screenshots/visualizations.png)
![Data cleaning workspace](screenshots/data-cleaning.png)
-->

## Cloud Deployment

Planned hosting: Streamlit Community Cloud.

1. Push the project files to GitHub, excluding local credentials and environments.
2. Create a Streamlit Cloud app from the repository and select `app.py` as the entry point.
3. Select Python 3.13 if available.
4. Add the API key in the app's Secrets settings as `GROQ_API_KEY = "your_key"` at the top level.
5. Deploy and verify dataset upload, AI queries, charts and cleaning in the hosted environment.
6. Replace the live demo placeholder above with the actual application URL.

## Security, Privacy and Limitations

- Use sample or non-confidential datasets. Analytical tool results and recent dialogue may be transmitted to the Groq API.
- API rate limits, token budgets and execution limits can interrupt requests. Waiting and retrying may help with temporary limits, but oversized requests may require narrower questions.
- The language model may misunderstand questions or interpret correct tool results incorrectly. Verify important outputs independently.
- Conversational context is bounded; older details may not be retained.
- Numerical-looking text columns are not necessarily treated as numerical variables. Inspect data types before interpreting correlations.
- Large or wide datasets and high-cardinality categories may require restricted previews or targeted analysis.
- This is a portfolio application, not a production-certified analytics platform. Cloud deployment and broader automated testing remain pending.

## Future Enhancements

- Automated regression tests for analytical tools and cleaning operations.
- More robust token budgeting and rate-limit-aware request handling.
- Explicit data type conversion and additional cleaning strategies.
- Time-series visualization and analysis.
- Natural-language chart selection and richer report exports.
- Database connectors and production-grade access controls.

## Conclusion

InsightAI demonstrates an end-to-end integration of agentic AI, deterministic data analytics and an interactive business intelligence workspace. The project combines natural-language analysis with practical dataset inspection, visualization and cleaning, while keeping analytical calculations separate from language-model interpretation.

## Author

**Aniket Pingle**  
Data Science & Analytics | AI and Machine Learning

GitHub: [aniket01104-cell](https://github.com/aniket01104-cell)

---

*InsightAI — AI-Powered Business Analytics Agent*
