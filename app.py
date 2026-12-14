# =====================================================
# InsightAI - Streamlit Application
# =====================================================
# AI-powered business analytics and workflow automation
# =====================================================

import hashlib
import uuid
import pandas as pd
import streamlit as st
import plotly.graph_objects as go

from agent import build_agent, run_agent
from tools import missing_counts
import traceback


# -----------------------------------------------------
# Page Configuration
# -----------------------------------------------------

st.set_page_config(
    page_title="InsightAI | Business Analytics Agent",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)


# -----------------------------------------------------
# Custom Styling
# -----------------------------------------------------

st.markdown("""
<style>

.block-container {
    padding-top: 2rem;
    padding-bottom: 2rem;
}

[data-testid="stMetric"] {
    border: 1px solid rgba(128,128,128,0.25);
    border-radius: 12px;
    padding: 18px;
}

[data-testid="stSidebar"] {
    border-right: 1px solid rgba(128,128,128,0.2);
}

.stButton > button {
    border-radius: 8px;
}

[data-testid="stChatMessage"] {
    border-radius: 12px;
}

</style>
""", unsafe_allow_html=True)


# -----------------------------------------------------
# Initialize Session State
# -----------------------------------------------------

defaults = {
    "df": None,
    "original_df": None,
    "cleaning_revision": 0,
    "agent": None,
    "messages": [],
    "file_id": None,
    "thread_id": str(uuid.uuid4())
}

for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value


# -----------------------------------------------------
# Dataset Loading
# -----------------------------------------------------

def load_dataset(file):
    """Load an uploaded CSV or Excel dataset."""

    if file.name.lower().endswith(".csv"):
        df = pd.read_csv(file)

    elif file.name.lower().endswith(".xlsx"):
        df = pd.read_excel(file, engine="openpyxl")

    else:
        raise ValueError("Unsupported file format.")

    if df.empty:
        raise ValueError("The uploaded dataset is empty.")

    df.columns = df.columns.astype(str)

    if not df.columns.is_unique:
        raise ValueError("Column names must be unique.")

    return df


# -----------------------------------------------------
# Data Cleaning Helpers
# -----------------------------------------------------

def clean_dataset(source, normalize_blanks, remove_duplicates, column, method, custom):
    """Return a cleaned copy; never mutate the active or original dataset."""
    result = source.copy(deep=True)
    if normalize_blanks:
        for name in result.columns:
            mask = result[name].map(lambda v: isinstance(v, str) and not v.strip())
            if mask.any():
                result[name] = result[name].mask(mask)
    if method != "Keep unchanged":
        series = result[column]
        missing = series.isna() | series.map(lambda v: isinstance(v, str) and not v.strip())
        if method == "Remove rows":
            result = result.loc[~missing].copy()
        elif missing.any():
            valid = series.loc[~missing]
            if method in ("Mean", "Median"):
                if not pd.api.types.is_numeric_dtype(series) or valid.empty:
                    raise ValueError("Mean and median require non-missing numerical values.")
                value = valid.mean() if method == "Mean" else valid.median()
            elif method == "Mode":
                modes = valid.mode()
                if modes.empty:
                    raise ValueError("No non-missing mode is available.")
                value = modes.iloc[0]
            else:
                if not custom.strip():
                    raise ValueError("Enter a non-blank custom value.")
                value = float(custom) if pd.api.types.is_numeric_dtype(series) else custom
            if pd.api.types.is_numeric_dtype(series):
                if not float("-inf") < float(value) < float("inf"):
                    raise ValueError("The replacement must be finite.")
                series = series.astype(float)
            else:
                series = series.astype(object)
            result[column] = series.mask(missing, value)
    # Remove duplicates last, including duplicates created by imputation.
    if remove_duplicates:
        result = result.drop_duplicates()
    if result.empty:
        raise ValueError("Cleaning would remove every record. Choose another operation.")
    return result.reset_index(drop=True)


def activate_dataset(candidate):
    """Build the replacement agent before committing data and resetting chat."""
    replacement = candidate.copy(deep=True)
    new_agent = build_agent(replacement)
    st.session_state.df = replacement
    st.session_state.agent = new_agent
    st.session_state.messages = []
    st.session_state.thread_id = str(uuid.uuid4())
    st.session_state.cleaning_revision += 1


# -----------------------------------------------------
# Sidebar
# -----------------------------------------------------

st.sidebar.title("📊 InsightAI")

st.sidebar.caption(
    "AI-Powered Business Analytics Agent"
)

st.sidebar.divider()

st.sidebar.subheader("Data Workspace")

uploaded_file = st.sidebar.file_uploader(
    "Upload your dataset",
    type=["csv", "xlsx"],
    help="Upload a CSV or Excel dataset for analysis."
)

st.sidebar.caption(
    "Use sample or non-confidential data. Analytical "
    "tool results may be sent to the Groq API."
)


# -----------------------------------------------------
# Process Uploaded File
# -----------------------------------------------------

if uploaded_file is not None:

    file_id = hashlib.sha256(
        uploaded_file.getvalue()
        + uploaded_file.name.encode()
    ).hexdigest()

    if st.session_state.file_id != file_id:

        # Clear previous dataset and conversation

        st.session_state.df = None
        st.session_state.original_df = None
        st.session_state.cleaning_revision += 1
        st.session_state.agent = None
        st.session_state.messages = []
        st.session_state.file_id = None
        st.session_state.thread_id = str(uuid.uuid4())

        try:
            with st.spinner("Preparing your dataset..."):

                uploaded_file.seek(0)

                df = load_dataset(uploaded_file)

                new_agent = build_agent(df)

                st.session_state.original_df = df.copy(deep=True)
                st.session_state.df = df
                st.session_state.agent = new_agent
                st.session_state.file_id = file_id

        except Exception:
            traceback.print_exc()
            st.error(
                "Unable to load the dataset or initialize "
                "the AI agent. Check your file and API setup."
            )
            st.stop()

    st.sidebar.success("Dataset loaded successfully")

    st.sidebar.caption(uploaded_file.name)

else:

    st.session_state.df = None
    st.session_state.original_df = None
    st.session_state.agent = None
    st.session_state.file_id = None
    st.session_state.messages = []


# -----------------------------------------------------
# Conversation Management
# -----------------------------------------------------

st.sidebar.divider()

if st.sidebar.button(
    "Clear Conversation",
    width="stretch"
):
    st.session_state.messages = []
    st.session_state.thread_id = str(uuid.uuid4())

    if st.session_state.df is not None:
        st.session_state.agent = build_agent(
            st.session_state.df
        )

    st.rerun()


# -----------------------------------------------------
# Suggested Questions
# -----------------------------------------------------

st.sidebar.subheader("Suggested Questions")

suggested_questions = [
    "Summarize this dataset.",
    "Check for missing values and duplicates.",
    "Show descriptive statistics.",
    "Identify correlations between numerical columns.",
    "What business insights can you find?"
]

selected_question = None

for i, question in enumerate(suggested_questions):

    if st.sidebar.button(
        question,
        key=f"suggestion_{i}",
        width="stretch",
        disabled=st.session_state.agent is None
    ):
        selected_question = question


# -----------------------------------------------------
# Sidebar Technology Information
# -----------------------------------------------------

st.sidebar.divider()

st.sidebar.markdown("**Powered by**")

st.sidebar.caption(
    "Groq · GPT-OSS 20B · LangChain · LangGraph"
)

st.sidebar.caption(
    "Python · Pandas · Streamlit"
)


# -----------------------------------------------------
# Main Application Header
# -----------------------------------------------------

st.title("InsightAI")

st.markdown(
    "#### AI-Powered Business Analytics "
    "& Workflow Automation Agent"
)

st.caption(
    "Transform your datasets into actionable insights "
    "using natural language."
)

st.divider()


# -----------------------------------------------------
# Welcome Screen
# -----------------------------------------------------

if st.session_state.df is None:

    st.info(
        "Upload a CSV or Excel dataset from the sidebar "
        "to start your analysis."
    )

    st.subheader("What can InsightAI do?")

    col1, col2, col3 = st.columns(3)

    with col1:
        st.markdown("### 📊 Data Exploration")
        st.write(
            "Understand dataset structure, statistics "
            "and important business metrics."
        )

    with col2:
        st.markdown("### 🤖 AI Analysis")
        st.write(
            "Ask questions in natural language and "
            "receive tool-based analytical answers."
        )

    with col3:
        st.markdown("### 🔍 Data Quality")
        st.write(
            "Identify missing values, duplicate "
            "records and numerical relationships."
        )

    st.stop()


# -----------------------------------------------------
# Dataset Overview
# -----------------------------------------------------

df = st.session_state.df
if st.session_state.original_df is None:
    st.session_state.original_df = df.copy(deep=True)

st.subheader("Dataset Overview")

col1, col2, col3, col4 = st.columns(4)

col1.metric(
    "Total Records",
    f"{df.shape[0]:,}"
)

col2.metric(
    "Total Columns",
    df.shape[1]
)

col3.metric(
    "Missing Values",
    f"{missing_counts(df).sum():,}"
)

col4.metric(
    "Duplicate Rows",
    f"{df.duplicated().sum():,}"
)

st.divider()


# -----------------------------------------------------
# Application Tabs
# -----------------------------------------------------

tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
    "🤖 AI Assistant",
    "📋 Data Preview",
    "🔍 Data Quality",
    "📊 Statistics",
    "📈 Visualizations",
    "🧹 Data Cleaning"
])


# -----------------------------------------------------
# Tab 1: AI Assistant
# -----------------------------------------------------

with tab1:

    st.subheader("Chat with your data")

    st.caption(
        "Ask questions about your dataset using "
        "natural language."
    )

    if not st.session_state.messages:
        st.info(
            "Try asking about averages, trends, "
            "rankings, missing values or business insights."
        )

    for message in st.session_state.messages:

        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    chat_area = st.container()

    user_query = st.chat_input(
        "Ask anything about your dataset..."
    )

    query = selected_question or user_query

    if query:

        st.session_state.messages.append({
            "role": "user",
            "content": query
        })

        with chat_area, st.chat_message("user"):
            st.markdown(query)

        with chat_area, st.chat_message("assistant"):

            try:
                with st.spinner("Analyzing your data..."):

                    response = run_agent(
                        st.session_state.agent,
                        query,
                        st.session_state.thread_id
                    )

                if not isinstance(response, str):
                    response = str(response)

                st.markdown(response)

            except Exception as e:
                traceback.print_exc()
                status = getattr(e, "status_code", None)
                if status == 413:
                    response = "The AI request exceeded the token budget. Clear Conversation or ask a narrower question."
                elif status == 429:
                    response = "Groq rate limit reached. Wait before trying again."
                elif status == 401:
                    response = "Groq authentication failed. Check the API key configuration."
                elif type(e).__name__ in ("APITimeoutError", "TimeoutError"):
                    response = "The AI request timed out. Try a narrower question."
                elif type(e).__name__ == "GraphRecursionError":
                    response = "The analysis reached its tool-call limit. Try a narrower question."
                elif isinstance(e, ValueError) and "no final answer" in str(e):
                    response = str(e)
                else:
                    response = "The AI request could not be completed. Check the terminal for error details."

                st.warning(response)

        st.session_state.messages.append({
            "role": "assistant",
            "content": response
        })


# -----------------------------------------------------
# Tab 2: Dataset Preview
# -----------------------------------------------------

with tab2:

    st.subheader("Dataset Preview")

    preview_rows = st.selectbox(
        "Number of rows to display",
        [5, 10, 25, 50, 100],
        index=1
    )

    st.dataframe(
        df.head(preview_rows),
        width="stretch"
    )

    st.subheader("Column Information")

    column_info = pd.DataFrame({
        "Column": df.columns,
        "Data Type": df.dtypes.astype(str).values,
        "Unique Values": df.nunique().values,
        "Missing Values": missing_counts(df).values
    })

    st.dataframe(
        column_info,
        width="stretch",
        hide_index=True
    )


# -----------------------------------------------------
# Tab 3: Data Quality
# -----------------------------------------------------

with tab3:

    st.subheader("Data Quality Assessment")
    st.caption("Missing values include nulls and whitespace-only cells. Assessment of the active dataset. The original upload is preserved.")

    missing = missing_counts(df)

    quality_report = pd.DataFrame({
        "Column": df.columns,
        "Missing Values": missing.values,
        "Missing Percentage": (
            missing.values / len(df) * 100
        ).round(2)
    })

    st.dataframe(
        quality_report,
        width="stretch",
        hide_index=True
    )

    if missing.sum() == 0:
        st.success("No missing values detected.")
    else:
        st.warning(
            f"{missing.sum():,} missing values detected."
        )

    duplicates = df.duplicated().sum()

    if duplicates == 0:
        st.success("No duplicate rows detected.")
    else:
        st.warning(
            f"{duplicates:,} duplicate rows detected."
        )

    numerical = df.select_dtypes(
        include="number"
    ).columns.tolist()

    non_numerical = df.select_dtypes(
        exclude="number"
    ).columns.tolist()

    left, right = st.columns(2)

    with left:
        st.markdown("**Numerical Columns**")
        st.write(numerical)

    with right:
        st.markdown("**Non-Numerical Columns**")
        st.write(non_numerical)


# -----------------------------------------------------
# Tab 4: Descriptive Statistics
# -----------------------------------------------------

with tab4:

    st.subheader("Descriptive Statistics")

    st.dataframe(
        df.describe(include="all").T,
        width="stretch"
    )

    numerical_df = df.select_dtypes(
        include="number"
    )

    if numerical_df.shape[1] >= 2:

        st.subheader("Correlation Matrix")

        st.dataframe(
            numerical_df.corr().round(4),
            width="stretch"
        )


# -----------------------------------------------------
# Tab 5: Interactive Visualizations
# -----------------------------------------------------
# Charts are calculated locally using Pandas and Plotly.
# No AI requests are made and the uploaded data is unchanged.

with tab5:
    st.subheader("Interactive Visualizations")
    st.caption("Choose a chart and columns to explore your dataset. No AI tokens are used.")

    palette = ["#E3B778", "#85B5D6", "#B6A1D5", "#D99191",
               "#91C5A5", "#D4C6A1", "#A6C9C7", "#C9A4BC"]
    numeric_cols = df.select_dtypes(include="number").columns.tolist()
    all_cols = df.columns.tolist()
    chart_type = st.selectbox("Chart type", [
        "Category distribution", "Donut chart", "Grouped analysis",
        "Histogram", "Scatter plot", "Box plot", "Correlation heatmap",
        "Missing values"
    ], key="viz_type")

    def category_values(column):
        """Represent null and blank categories explicitly for charting only."""
        values = df[column].astype("string")
        return values.mask(values.str.strip().eq("")).fillna("(Missing)")

    def finite_values(column):
        """Exclude non-finite numerical values from charts, not the source."""
        return df[column].replace([float("inf"), float("-inf")], float("nan"))

    fig = None
    if chart_type in ("Category distribution", "Donut chart"):
        column = st.selectbox("Category column", all_cols, key="viz_category")
        counts = category_values(column).value_counts()
        top = counts.head(15)
        labels = top.index.tolist()
        values = top.tolist()
        if len(counts) > 15:
            labels.append("Other categories (combined)")
            values.append(int(counts.iloc[15:].sum()))
            st.caption("Showing the 15 most frequent categories; remaining categories are combined.")
        if chart_type == "Donut chart":
            fig = go.Figure(go.Pie(labels=labels, values=values, hole=0.48,
                                   marker=dict(colors=palette), sort=False))
        else:
            fig = go.Figure(go.Bar(x=labels, y=values, marker_color=palette[0]))
            fig.update_layout(xaxis_title=column, yaxis_title="Record count")
        fig.update_layout(title=f"Distribution of {column}")

    elif chart_type == "Grouped analysis":
        if not numeric_cols:
            st.info("A numerical column is required for grouped analysis.")
        else:
            group = st.selectbox("Group by", all_cols, key="viz_group")
            value = st.selectbox("Numerical value", numeric_cols, key="viz_value")
            operation = st.selectbox("Aggregation", ["sum", "mean", "median", "count", "min", "max"], key="viz_agg")
            grouped = finite_values(value).groupby(category_values(group)).agg(operation).sort_values(ascending=False)
            top = grouped.dropna().head(20)
            st.caption(f"Showing {len(top)} of {len(grouped)} groups, ranked by {operation}. Missing numerical values are excluded; duplicate records are retained.")
            fig = go.Figure(go.Bar(x=top.index.tolist(), y=top.tolist(), marker_color=palette[1]))
            fig.update_layout(title=f"{operation.title()} of {value} by {group}", xaxis_title=group, yaxis_title=f"{operation.title()} of {value}")

    elif chart_type in ("Histogram", "Scatter plot", "Box plot"):
        required = 2 if chart_type == "Scatter plot" else 1
        if len(numeric_cols) < required:
            st.info(f"This chart requires at least {required} numerical column(s).")
        else:
            x = st.selectbox("Numerical column" if required == 1 else "X axis", numeric_cols, key="viz_x")
            if chart_type == "Histogram":
                bins = st.slider("Number of bins", 5, 60, 25, key="viz_bins")
                fig = go.Figure(go.Histogram(x=finite_values(x).dropna(), nbinsx=bins, marker_color=palette[0]))
                fig.update_layout(title=f"Distribution of {x}", xaxis_title=x, yaxis_title="Frequency")
            elif chart_type == "Box plot":
                fig = go.Figure(go.Box(y=finite_values(x).dropna(), name=x, marker_color=palette[2]))
                fig.update_layout(title=f"Box plot of {x}", yaxis_title=x)
            else:
                y = st.selectbox("Y axis", [c for c in numeric_cols if c != x], key="viz_y")
                points = pd.DataFrame({"x": finite_values(x), "y": finite_values(y)}).dropna()
                if len(points) > 5000:
                    points = points.sample(5000, random_state=42)
                    st.caption("Displaying a reproducible sample of 5,000 valid records.")
                fig = go.Figure(go.Scattergl(x=points["x"], y=points["y"], mode="markers", marker=dict(color=palette[1], opacity=0.65)))
                fig.update_layout(title=f"{x} vs {y}", xaxis_title=x, yaxis_title=y)
            st.caption("Missing and infinite numerical values are excluded from the chart.")

    elif chart_type == "Correlation heatmap":
        if len(numeric_cols) < 2:
            st.info("At least two numerical columns are required.")
        else:
            chosen = st.multiselect("Numerical columns (maximum 20)", numeric_cols, default=numeric_cols[:10], max_selections=20, key="viz_corr")
            if len(chosen) < 2:
                st.info("Select at least two columns.")
            else:
                corr = df[chosen].replace([float("inf"), float("-inf")], float("nan")).corr()
                fig = go.Figure(go.Heatmap(z=corr.values, x=chosen, y=chosen, zmin=-1, zmax=1,
                    colorscale=[[0, "#B97985"], [0.5, "#34423C"], [1, "#E3B778"]],
                    hovertemplate="%{y} / %{x}: %{z:.4f}<extra></extra>"))
                fig.update_layout(title="Pearson correlation heatmap")
                st.caption("Uses numerical columns as stored; undefined correlations appear blank.")

    elif chart_type == "Missing values":
        missing = missing_counts(df)
        missing = missing[missing > 0].sort_values(ascending=False)
        if missing.empty:
            st.success("No missing values detected.")
        else:
            top = missing.head(30)
            fig = go.Figure(go.Bar(x=top.index.tolist(), y=top.tolist(), marker_color=palette[3]))
            fig.update_layout(title="Missing values by column", yaxis_title="Missing cells")
            st.caption(f"Showing {len(top)} of {len(missing)} affected columns. Includes null and whitespace-only cells.")

    if fig is not None:
        # Use a subdued, contrasting palette consistent with the forest theme.
        fig.update_layout(template="plotly_dark", paper_bgcolor="#18241F",
                          plot_bgcolor="#25352D", font=dict(color="#DFE8E1"),
                          colorway=palette, height=480,
                          margin=dict(l=40, r=30, t=65, b=65))
        fig.update_xaxes(gridcolor="#405148", automargin=True)
        fig.update_yaxes(gridcolor="#405148", automargin=True)
        st.plotly_chart(fig, theme=None, width="stretch", key="insightai_visualization")


# -----------------------------------------------------
# Tab 6: Data Cleaning Workspace
# -----------------------------------------------------
# All operations run locally. Preview is non-destructive.
# Applying or restoring data rebuilds the dataset-specific AI agent.

with tab6:
    st.subheader("Data Cleaning Workspace")
    st.caption("Preview changes before applying. No AI tokens are used for cleaning.")
    st.info("Applying or restoring a dataset clears the conversation and updates all analysis tabs. Download any existing analysis report first.")
    revision = st.session_state.cleaning_revision
    normalize = st.checkbox("Convert whitespace-only cells to missing values", key=f"clean_blank_{revision}")
    deduplicate = st.checkbox("Remove duplicate rows", key=f"clean_dup_{revision}")
    column = st.selectbox("Column to handle missing values", df.columns.tolist(), key=f"clean_col_{revision}")
    methods = ["Keep unchanged", "Remove rows", "Mode", "Custom value"]
    if pd.api.types.is_numeric_dtype(df[column]):
        methods += ["Mean", "Median"]
    method = st.selectbox("Missing value treatment", methods, key=f"clean_method_{revision}_{column}")
    custom = st.text_input("Custom replacement value", key=f"clean_custom_{revision}") if method == "Custom value" else ""
    if method == "Mode":
        st.caption("If multiple modes exist, the first mode returned by Pandas is used.")
    st.caption("Missing-value treatment applies only to the selected column. Duplicate removal runs last. Repeat for other columns if needed.")
    candidate = None
    try:
        candidate = clean_dataset(df, normalize, deduplicate, column, method, custom)
        st.markdown("**Before and after preview**")
        comparison = pd.DataFrame({
            "Metric": ["Records", "Columns", "Missing values", "Duplicate rows"],
            "Before": [len(df), len(df.columns), int(missing_counts(df).sum()), int(df.duplicated().sum())],
            "After": [len(candidate), len(candidate.columns), int(missing_counts(candidate).sum()), int(candidate.duplicated().sum())]
        })
        st.dataframe(comparison, hide_index=True, width="stretch")
        st.dataframe(candidate.head(10), width="stretch")
    except Exception as exc:
        st.warning(f"Preview unavailable: {exc}")
    left, right = st.columns(2)
    with left:
        if st.button("Apply cleaning", type="primary", width="stretch", disabled=candidate is None or candidate.equals(df)):
            try:
                activate_dataset(candidate)
            except Exception:
                traceback.print_exc()
                st.error("Unable to initialize the cleaned dataset. Existing data was retained.")
            else:
                st.rerun()
    with right:
        if st.button("Restore original dataset", width="stretch", disabled=df.equals(st.session_state.original_df)):
            try:
                activate_dataset(st.session_state.original_df)
            except Exception:
                traceback.print_exc()
                st.error("Unable to restore the dataset. Existing data was retained.")
            else:
                st.rerun()
    st.download_button("Download active dataset (CSV)", data=df.to_csv(index=False).encode("utf-8"),
                       file_name="insightai_cleaned.csv", mime="text/csv", width="stretch")


# -----------------------------------------------------
# Download Conversation Report
# -----------------------------------------------------

if st.session_state.messages:

    st.sidebar.divider()

    report = "INSIGHTAI - ANALYTICAL REPORT\n"
    report += "=" * 50 + "\n\n"

    for message in st.session_state.messages:

        report += (
            message["role"].upper()
            + ":\n"
            + message["content"]
            + "\n\n"
        )

    st.sidebar.download_button(
        label="Download Analysis Report",
        data=report,
        file_name="insightai_report.txt",
        mime="text/plain",
        width="stretch"
    )


# -----------------------------------------------------
# Footer
# -----------------------------------------------------

st.divider()

st.caption(
    "InsightAI | Developed by Aniket Pingle | "
    "AI-Powered Business Analytics"
)
