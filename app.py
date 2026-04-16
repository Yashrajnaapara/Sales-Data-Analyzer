import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import os
from data_loader import load_data, read_csv_with_encoding
from optimizer import resource_optimization
from report_generator import generate_report, generate_pdf_report, sanitize_dataframe

# ──────────────────────────────────────────────────────────────────────────────
# Page configuration
# ──────────────────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Sales Data Analysis",
    page_icon="📊",
    layout="wide"
)

st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 2rem;
    }
    .metric-card {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        margin: 0.5rem 0;
    }
</style>
""", unsafe_allow_html=True)


# ──────────────────────────────────────────────────────────────────────────────
# Helpers
# ──────────────────────────────────────────────────────────────────────────────
def format_currency(amount, symbol="$"):
    """Format large numbers with optional currency symbol."""
    try:
        amount = float(amount)
    except (TypeError, ValueError):
        return str(amount)
    if abs(amount) >= 1e9:
        return f"{symbol}{amount/1e9:.2f}B"
    elif abs(amount) >= 1e6:
        return f"{symbol}{amount/1e6:.2f}M"
    elif abs(amount) >= 1e3:
        return f"{symbol}{amount:,.2f}"
    else:
        return f"{symbol}{amount:.2f}"


def suggest_revenue_column(df):
    """
    Suggest the most likely revenue column.
    Priority: column whose name contains 'revenue','sales','amount','price','total','income','profit'.
    Fallback: numeric column with the highest total (original heuristic).
    """
    priority_keywords = ['revenue', 'sales', 'amount', 'total', 'income', 'profit', 'price', 'value']
    numeric_cols = df.select_dtypes(include='number').columns.tolist()

    for kw in priority_keywords:
        for col in numeric_cols:
            if kw in col.lower():
                return col

    # Fallback: max-total heuristic
    if numeric_cols:
        return max(numeric_cols, key=lambda c: df[c].sum())
    return None


def detect_time_column(df):
    """Return the name of the first datetime column, or None."""
    for col in df.columns:
        if pd.api.types.is_datetime64_any_dtype(df[col]):
            return col
    return None


# ──────────────────────────────────────────────────────────────────────────────
# Main app
# ──────────────────────────────────────────────────────────────────────────────
def main():
    st.markdown('<div class="main-header">📊 Mini BI Engine Dashboard</div>', unsafe_allow_html=True)

    # ── Sidebar navigation ────────────────────────────────────────────────────
    st.sidebar.title("Navigation")
    page = st.sidebar.radio("Choose Analysis", [
        "Overview",
        "Data Profiling",
        "Revenue Analysis",
        "Top Entities",
        "Pareto Analysis",
        "Seasonality",
        "Volatility Analysis",
        "Revenue Concentration",
        "Optimization",
        "Reports"
    ])

    # ── File upload ───────────────────────────────────────────────────────────
    st.sidebar.header("Data Upload")
    uploaded_file = st.sidebar.file_uploader("Upload CSV file", type=['csv'])

    # ── Load data (FIX #7: always refresh session state on new upload) ────────
    if uploaded_file is not None:
        # Use file name + size as a unique key to detect new uploads
        file_key = f"{uploaded_file.name}_{uploaded_file.size}"
        if st.session_state.get('_file_key') != file_key:
            try:
                df = load_data(uploaded_file)
                st.session_state.df = df
                st.session_state._file_key = file_key
                st.success(f"✅ '{uploaded_file.name}' loaded — {len(df):,} rows × {df.shape[1]} columns")
            except Exception as e:
                st.error(f"❌ Error reading file: {str(e)}")
                st.info("Supported encodings: UTF-8, Latin-1, ISO-8859-1, CP1252, UTF-16, ASCII")
                return
        else:
            df = st.session_state.df
    elif 'df' in st.session_state and st.session_state.df is not None:
        df = st.session_state.df
    else:
        st.info("👋 Welcome to the Mini BI Engine! To get started, please upload a dataset.")
        main_upload = st.file_uploader("Upload your data here (CSV only):", type=['csv'], key="main_upload")
        if main_upload is not None:
            try:
                df = load_data(main_upload)
                st.session_state.df = df
                file_key = f"{main_upload.name}_{main_upload.size}"
                st.session_state._file_key = file_key
            except Exception as e:
                st.error(f"❌ Error reading file: {str(e)}")
                return
        else:
            st.warning("Awaiting file upload... Navigation is locked until a dataset is provided.")
            return

    df = st.session_state.df

    if len(df) > 500000:
        st.sidebar.warning("⚠️ **Large dataset detected.** The app's visualizations or optimizations may slow down or crash due to high memory usage.")

    # ── FIX #2: User selects revenue column (smart default suggestion) ─────────
    numeric_cols = df.select_dtypes(include='number').columns.tolist()
    if not numeric_cols:
        st.error("❌ No numeric columns found in this dataset. Cannot perform analysis.")
        return

    suggested = suggest_revenue_column(df)
    default_idx = numeric_cols.index(suggested) if suggested in numeric_cols else 0

    st.sidebar.subheader("Column Configuration")
    revenue_column = st.sidebar.selectbox(
        "💰 Revenue / Value column",
        options=numeric_cols,
        index=default_idx,
        help="Select the column that represents revenue, sales, or the main numeric metric."
    )

    # Currency symbol selector
    currency_symbol = st.sidebar.selectbox(
        "Currency symbol",
        options=["$", "₹", "€", "£", "¥", "₩", "none"],
        index=0
    )
    if currency_symbol == "none":
        currency_symbol = ""

    # Patch format_currency to use selected symbol
    import functools
    fmt = functools.partial(format_currency, symbol=currency_symbol)

    # ── Detect categorical columns for grouping ────────────────────────────────
    categorical_cols = df.select_dtypes(include=['object', 'category']).columns.tolist()
    group_column = None
    if categorical_cols:
        group_column = st.sidebar.selectbox(
            "🗂️ Group by (entity column)",
            options=categorical_cols,
            index=0,
            help="Choose a categorical column for Top Entities, Pareto, Volatility, and Concentration analyses."
        )
    else:
        st.sidebar.warning("⚠️ No categorical columns found. Entity-based analysis pages will be limited.")

    # ── Route to pages ─────────────────────────────────────────────────────────
    if page == "Overview":
        show_overview(df, revenue_column, group_column, fmt)
    elif page == "Data Profiling":
        show_data_profiling(df)
    elif page == "Revenue Analysis":
        show_revenue_analysis(df, revenue_column, fmt)
    elif page == "Top Entities":
        show_top_entities(df, revenue_column, group_column, fmt)
    elif page == "Pareto Analysis":
        show_pareto_analysis(df, revenue_column, group_column, fmt)
    elif page == "Seasonality":
        show_seasonality(df, revenue_column, fmt)
    elif page == "Volatility Analysis":
        show_volatility_analysis(df, revenue_column, group_column, fmt)
    elif page == "Revenue Concentration":
        show_revenue_concentration(df, revenue_column, group_column, fmt)
    elif page == "Optimization":
        show_optimization(df, revenue_column, group_column, fmt)
    elif page == "Reports":
        show_reports(df)


# ──────────────────────────────────────────────────────────────────────────────
# Page: Overview
# ──────────────────────────────────────────────────────────────────────────────
def show_overview(df, revenue_column, group_column, fmt):
    st.header("📈 Overview Dashboard")

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Total Revenue", fmt(df[revenue_column].sum()))
    with col2:
        st.metric("Average Revenue", fmt(df[revenue_column].mean()))
    with col3:
        st.metric("Total Records", f"{len(df):,}")
    with col4:
        if group_column and group_column in df.columns:
            st.metric(f"Unique {group_column}", df[group_column].nunique())
        else:
            st.metric("Unique Entities", "N/A")

    # ── FIX #3: Dynamic time-based charts ─────────────────────────────────────
    if "Year" in df.columns:
        st.subheader("Revenue by Year")
        yearly_revenue = df.groupby("Year")[revenue_column].sum().sort_index()
        fig, ax = plt.subplots(figsize=(10, 5))
        bars = ax.bar(yearly_revenue.index.astype(str), yearly_revenue.values, color='steelblue')
        ax.set_title("Revenue by Year")
        ax.set_xlabel("Year")
        ax.set_ylabel("Revenue")
        for bar in bars:
            h = bar.get_height()
            ax.text(bar.get_x() + bar.get_width() / 2., h, fmt(h), ha='center', va='bottom', fontsize=8)
        st.pyplot(fig)
        plt.close(fig)

    if "Month" in df.columns:
        st.subheader("Revenue by Month")
        monthly_revenue = df.groupby("Month")[revenue_column].sum().sort_index()
        fig, ax = plt.subplots(figsize=(12, 5))
        bars = ax.bar(monthly_revenue.index.astype(str), monthly_revenue.values, color='teal')
        ax.set_title("Revenue by Month")
        ax.set_xlabel("Month")
        ax.set_ylabel("Revenue")
        for bar in bars:
            h = bar.get_height()
            ax.text(bar.get_x() + bar.get_width() / 2., h, fmt(h), ha='center', va='bottom', fontsize=8)
        st.pyplot(fig)
        plt.close(fig)

    # If no time columns, show distribution instead
    if "Year" not in df.columns and "Month" not in df.columns:
        st.info("ℹ️ No time columns detected. Showing revenue distribution instead.")
        fig, ax = plt.subplots(figsize=(10, 5))
        ax.hist(df[revenue_column].dropna(), bins=40, color='steelblue', edgecolor='white')
        ax.set_title(f"Distribution of {revenue_column}")
        ax.set_xlabel(revenue_column)
        ax.set_ylabel("Frequency")
        st.pyplot(fig)
        plt.close(fig)


# ──────────────────────────────────────────────────────────────────────────────
# Page: Data Profiling
# ──────────────────────────────────────────────────────────────────────────────
def show_data_profiling(df):
    st.header("🔍 Data Profiling")

    col1, col2 = st.columns(2)
    with col1:
        st.subheader("Dataset Shape")
        st.write(f"**Rows:** {df.shape[0]:,}")
        st.write(f"**Columns:** {df.shape[1]}")
    with col2:
        st.subheader("Data Types")
        dtypes = df.dtypes.value_counts().rename(index=str)
        st.bar_chart(dtypes)

    st.subheader("Column Information")
    col_info = pd.DataFrame({
        'Column': df.columns,
        'Type': df.dtypes.values,
        'Non-Null Count': df.notnull().sum().values,
        'Null %': (df.isnull().sum() / len(df) * 100).round(2).values,
        'Unique Values': df.nunique().values
    })
    st.dataframe(col_info, use_container_width=True)

    st.subheader("Numerical Statistics")
    numerical_cols = df.select_dtypes(include='number').columns
    if len(numerical_cols) > 0:
        st.dataframe(df[numerical_cols].describe(), use_container_width=True)

    st.subheader("Sample Data (first 50 rows)")
    st.dataframe(df.head(50), use_container_width=True)

    st.markdown("---")
    st.header("📊 Advanced Visualizations")

    if len(numerical_cols) >= 2:
        st.subheader("Correlation Heatmap (Numeric Columns)")
        fig_heat, ax_heat = plt.subplots(figsize=(10, 6))
        corr = df[numerical_cols].corr()
        sns.heatmap(corr, annot=True, cmap="coolwarm", fmt=".2f", ax=ax_heat)
        st.pyplot(fig_heat)
        plt.close(fig_heat)

    categorical_cols = df.select_dtypes(include=['object', 'category', 'string']).columns
    if len(categorical_cols) > 0:
        st.subheader("Categorical Distributions")
        selected_cat_col = st.selectbox("Select a Categorical Column:", categorical_cols, key="cat_viz_select")
        
        counts = df[selected_cat_col].value_counts().head(20) # Top 20 to avoid visual clutter
        
        fig_cat, ax_cat = plt.subplots(figsize=(10, 5))
        counts.plot(kind='bar', ax=ax_cat, color='steelblue', edgecolor='black')
        ax_cat.set_title(f"Top Categories in {selected_cat_col}")
        ax_cat.set_xlabel(selected_cat_col)
        ax_cat.set_ylabel("Count")
        plt.xticks(rotation=45, ha='right')
        st.pyplot(fig_cat)
        plt.close(fig_cat)


# ──────────────────────────────────────────────────────────────────────────────
# Page: Revenue Analysis
# ──────────────────────────────────────────────────────────────────────────────
def show_revenue_analysis(df, revenue_column, fmt):
    st.header("💰 Revenue Analysis")

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Total", fmt(df[revenue_column].sum()))
    with col2:
        st.metric("Average", fmt(df[revenue_column].mean()))
    with col3:
        st.metric("Peak", fmt(df[revenue_column].max()))
    with col4:
        st.metric("Minimum", fmt(df[revenue_column].min()))

    st.subheader("Revenue Distribution")
    fig, ax = plt.subplots(figsize=(10, 5))
    ax.hist(df[revenue_column].dropna(), bins=50, edgecolor='black', color='steelblue')
    ax.set_title(f"Distribution of {revenue_column}")
    ax.set_xlabel(revenue_column)
    ax.set_ylabel("Frequency")
    st.pyplot(fig)
    plt.close(fig)

    st.subheader("Box Plot")
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.boxplot(df[revenue_column].dropna(), vert=False, patch_artist=True,
               boxprops=dict(facecolor='lightblue'))
    ax.set_title(f"Box Plot — {revenue_column}")
    ax.set_xlabel(revenue_column)
    st.pyplot(fig)
    plt.close(fig)


# ──────────────────────────────────────────────────────────────────────────────
# Page: Top Entities
# ──────────────────────────────────────────────────────────────────────────────
def show_top_entities(df, revenue_column, group_column, fmt):
    st.header("🏆 Top Entities Analysis")

    if not group_column or group_column not in df.columns:
        st.error("No grouping column selected. Please choose a categorical column in the sidebar.")
        return

    grouped = df.groupby(group_column)[revenue_column].sum().reset_index()
    grouped = grouped.sort_values(by=revenue_column, ascending=False)

    # FIX #10: Guard against fewer entities than slider minimum
    n_entities = len(grouped)
    if n_entities < 2:
        st.warning(f"Only {n_entities} unique value(s) in '{group_column}'. Not enough for comparison.")
        st.dataframe(grouped)
        return

    slider_min = min(2, n_entities)
    slider_max = min(50, n_entities)
    slider_default = min(10, n_entities)
    top_n = st.slider("Number of top entities to show", slider_min, slider_max, slider_default)

    display_df = grouped.head(top_n).copy()
    display_df[revenue_column] = display_df[revenue_column].apply(fmt)
    st.dataframe(display_df, use_container_width=True)

    fig, ax = plt.subplots(figsize=(12, 6))
    top_data = grouped.head(top_n)
    bars = ax.bar(range(len(top_data)), top_data[revenue_column], color='steelblue')
    ax.set_title(f"Top {top_n} {group_column} by {revenue_column}")
    ax.set_xlabel(group_column)
    ax.set_ylabel(revenue_column)
    ax.set_xticks(range(len(top_data)))
    ax.set_xticklabels(top_data[group_column], rotation=45, ha='right', fontsize=8)
    for bar in bars:
        h = bar.get_height()
        ax.text(bar.get_x() + bar.get_width() / 2., h, fmt(h),
                ha='center', va='bottom', rotation=45, fontsize=7)
    plt.tight_layout()
    st.pyplot(fig)
    plt.close(fig)


# ──────────────────────────────────────────────────────────────────────────────
# Page: Pareto Analysis
# ──────────────────────────────────────────────────────────────────────────────
def show_pareto_analysis(df, revenue_column, group_column, fmt):
    st.header("📊 Pareto Analysis (80/20 Rule)")

    if not group_column or group_column not in df.columns:
        st.error("No grouping column selected. Please choose a categorical column in the sidebar.")
        return

    grouped = df.groupby(group_column)[revenue_column].sum().reset_index()
    grouped = grouped.sort_values(by=revenue_column, ascending=False).reset_index(drop=True)
    grouped['Cumulative_%'] = grouped[revenue_column].cumsum() / grouped[revenue_column].sum() * 100

    pareto_cutoff = grouped[grouped['Cumulative_%'] <= 80]

    st.subheader(f"{group_column} contributing to 80% of {revenue_column}:")
    display_df = pareto_cutoff.copy()
    display_df[revenue_column] = display_df[revenue_column].apply(fmt)
    st.dataframe(display_df, use_container_width=True)

    # Pareto chart
    n_show = min(30, len(grouped))
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15, 6))

    ax1.bar(range(n_show), grouped.head(n_show)[revenue_column], color='steelblue')
    ax1.set_title(f"Individual {group_column} Contributions (top {n_show})")
    ax1.set_xlabel(f"{group_column} Rank")
    ax1.set_ylabel(revenue_column)

    ax2.plot(range(n_show), grouped.head(n_show)['Cumulative_%'], 'r-o', markersize=4)
    ax2.axhline(y=80, color='g', linestyle='--', label='80% threshold')
    ax2.set_title("Cumulative Revenue %")
    ax2.set_xlabel(f"Number of {group_column}")
    ax2.set_ylabel("Cumulative %")
    ax2.legend()

    plt.tight_layout()
    st.pyplot(fig)
    plt.close(fig)


# ──────────────────────────────────────────────────────────────────────────────
# Page: Seasonality
# ──────────────────────────────────────────────────────────────────────────────
def show_seasonality(df, revenue_column, fmt):
    st.header("📅 Seasonality Analysis")

    # FIX #1 & #12: Support Year, Month, DayOfWeek, or any numeric time column
    time_candidates = ["Month", "Year", "DayOfWeek", "Day"]
    available = [c for c in time_candidates if c in df.columns]

    if not available:
        st.warning("⚠️ No time columns (Month, Year, Day, DayOfWeek) found in this dataset.")
        st.info("Upload a dataset with a date column, or ensure Month/Year columns exist.")
        return

    time_col = st.selectbox("Select time dimension for seasonality", available)

    group = df.groupby(time_col)[revenue_column].mean().sort_index()
    overall_avg = group.mean()
    seasonality = group / overall_avg

    seasonality_df = pd.DataFrame({
        time_col: group.index,
        'Average_Revenue': group.values,
        'Seasonality_Index': seasonality.values
    })
    display_df = seasonality_df.copy()
    display_df['Average_Revenue'] = display_df['Average_Revenue'].apply(fmt)
    st.dataframe(display_df, use_container_width=True)

    fig, ax = plt.subplots(figsize=(12, 5))
    bars = ax.bar(seasonality_df[time_col].astype(str), seasonality_df['Seasonality_Index'],
                  color='teal')
    ax.axhline(y=1.0, color='r', linestyle='--', label='Average (= 1.0)')
    ax.set_title(f"Seasonality Index by {time_col}")
    ax.set_xlabel(time_col)
    ax.set_ylabel("Seasonality Index")
    ax.legend()
    plt.xticks(rotation=45, ha='right')
    plt.tight_layout()
    st.pyplot(fig)
    plt.close(fig)


# ──────────────────────────────────────────────────────────────────────────────
# Page: Volatility Analysis
# ──────────────────────────────────────────────────────────────────────────────
def show_volatility_analysis(df, revenue_column, group_column, fmt):
    st.header("📈 Revenue Volatility Analysis")

    st.info("**What is Volatility Analysis?**\n\nThis analysis helps identify which entities have the most unstable or fluctuating revenue over time. A high Coefficient of Variation (CV) means the revenue is highly unpredictable and volatile, while a low CV indicates steady, reliable revenue.")

    if not group_column or group_column not in df.columns:
        st.error("No grouping column selected. Please choose a categorical column in the sidebar.")
        return

    stats = df.groupby(group_column)[revenue_column].agg(["mean", "std"]).reset_index()
    stats["CV"] = stats["std"] / stats["mean"]
    stats_sorted = stats.sort_values(by="CV", ascending=False).reset_index(drop=True)

    st.subheader(f"{group_column} by Revenue Volatility (CV = std/mean)")
    display_df = stats_sorted.copy()
    display_df["mean"] = display_df["mean"].apply(fmt)
    # FIX #17: Use selected currency symbol, not hardcoded "$"
    display_df["std"] = display_df["std"].apply(fmt)
    st.dataframe(display_df, use_container_width=True)

    n_show = min(15, len(stats_sorted))
    fig, ax = plt.subplots(figsize=(12, 5))
    top_volatile = stats_sorted.head(n_show)
    ax.bar(range(n_show), top_volatile['CV'], color='tomato')
    ax.set_title(f"Top {n_show} Most Volatile {group_column}")
    ax.set_xlabel(group_column)
    ax.set_ylabel("Coefficient of Variation (CV)")
    ax.set_xticks(range(n_show))
    ax.set_xticklabels(top_volatile[group_column], rotation=45, ha='right', fontsize=8)
    plt.tight_layout()
    st.pyplot(fig)
    plt.close(fig)


# ──────────────────────────────────────────────────────────────────────────────
# Page: Revenue Concentration
# ──────────────────────────────────────────────────────────────────────────────
def show_revenue_concentration(df, revenue_column, group_column, fmt):
    st.header("🎯 Revenue Concentration Analysis")

    if not group_column or group_column not in df.columns:
        st.error("No grouping column selected. Please choose a categorical column in the sidebar.")
        return

    grouped = df.groupby(group_column)[revenue_column].sum().reset_index()
    grouped = grouped.sort_values(by=revenue_column, ascending=False).reset_index(drop=True)

    # FIX: ensure at least 1 entity in top 20%
    top_20_count = max(1, int(len(grouped) * 0.2))
    top_20_revenue = grouped.head(top_20_count)[revenue_column].sum()
    total_revenue = grouped[revenue_column].sum()
    concentration = (top_20_revenue / total_revenue * 100) if total_revenue > 0 else 0

    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric(f"Top 20% {group_column} Revenue", fmt(top_20_revenue))
    with col2:
        st.metric("Total Revenue", fmt(total_revenue))
    with col3:
        st.metric("Concentration %", f"{concentration:.1f}%")

    fig, ax = plt.subplots(figsize=(8, 6))
    labels = [f'Top 20% {group_column}\n({top_20_count} entities)',
              f'Other 80% {group_column}\n({len(grouped) - top_20_count} entities)']
    sizes = [concentration, 100 - concentration]
    colors = ['#e74c3c', '#3498db']
    ax.pie(sizes, labels=labels, autopct='%1.1f%%', startangle=90, colors=colors)
    ax.set_title("Revenue Concentration (80/20)")
    st.pyplot(fig)
    plt.close(fig)


# ──────────────────────────────────────────────────────────────────────────────
# Page: Optimization
# ──────────────────────────────────────────────────────────────────────────────
def show_optimization(df, revenue_column, group_column, fmt):
    st.header("🎯 Resource Optimization")

    st.info("**What is Resource Optimization?**\n\nResource Optimization is a mathematical approach to allocating a limited budget (or resources) across multiple entities to maximize expected returns while minimizing potential risk. It helps answer the question: *'Where should I invest my resources to get the best outcome with the least amount of uncertainty?'*")

    if not group_column or group_column not in df.columns:
        st.error("No grouping column selected. Please choose a categorical column in the sidebar.")
        return

    # FIX #5: Pass slider values into optimizer; FIX #4: Use real results
    volatility_stats = df.groupby(group_column)[revenue_column].agg(["mean", "std"]).reset_index()
    volatility_stats["CV"] = volatility_stats["std"] / volatility_stats["mean"]
    # Fill NaN CV (entities with a single record) with 0
    volatility_stats["CV"] = volatility_stats["CV"].fillna(0)

    revenue_scores = dict(zip(volatility_stats[group_column], volatility_stats["mean"]))
    risk_scores = dict(zip(volatility_stats[group_column], volatility_stats["CV"]))

    st.subheader("Optimization Parameters")
    col1, col2 = st.columns(2)
    with col1:
        total_budget = st.slider("Total Budget (units)", 10, 500, 100)
    with col2:
        risk_weight = st.slider("Risk Weight (0 = ignore risk, 1 = max caution)", 0.0, 1.0, 0.5, 0.1)

    if st.button("▶ Run Optimization"):
        try:
            results = resource_optimization(revenue_scores, risk_scores, total_budget, risk_weight)

            if not results:
                st.warning("Optimization returned no allocations. Try adjusting budget or risk weight.")
            else:
                st.subheader("Optimization Results")
                results_df = pd.DataFrame(results)
                results_df.columns = [group_column, 'Investment (units)', f'Expected {revenue_column}']
                results_df[f'Expected {revenue_column}'] = results_df[f'Expected {revenue_column}'].apply(fmt)
                st.dataframe(results_df, use_container_width=True)

                st.metric("Total Allocated Budget", f"{sum(r['investment'] for r in results):.2f} units")
        except Exception as e:
            st.error(f"Optimization failed: {str(e)}")
            st.info("Make sure the PuLP library is installed: `pip install pulp`")
            
    st.markdown("---")
    st.markdown("""
    ### 🧮 How is this calculated?
    The optimization engine uses **Linear Programming** (via the PuLP library) to find the best allocation strategy:
    1. **Expected Revenue (Reward):** Calculated as the historical average revenue for each entity.
    2. **Risk (Volatility):** Calculated as the Coefficient of Variation (CV = Standard Deviation / Mean). Higher CV means higher volatility/risk.
    3. **Objective:** The algorithm tries to maximize a combined score: `(Expected Revenue) - (Risk Weight × Risk)`.
    4. **Constraints:** The total allocated units cannot exceed your **Total Budget**, and each entity can receive a maximum of **10 units** to ensure diversification.
    """)


# ──────────────────────────────────────────────────────────────────────────────
# Page: Reports
# ──────────────────────────────────────────────────────────────────────────────
def show_reports(df):
    st.header("📄 Reports & Exports")

    st.subheader("Dataset Summary")
    st.dataframe(df.describe(), use_container_width=True)

    st.markdown("---")
    st.subheader("🔍 Filter Data Before Export")
    
    all_columns = df.columns.tolist()
    selected_cols = st.multiselect("Select columns to include in export:", all_columns, default=all_columns)
    
    export_df = df[selected_cols].copy()
    if 'Year' in export_df.columns:
        min_year = int(export_df['Year'].min())
        max_year = int(export_df['Year'].max())
        if min_year < max_year:
            year_range = st.slider("Filter by Year Range:", min_value=min_year, max_value=max_year, value=(min_year, max_year))
            export_df = export_df[(export_df['Year'] >= year_range[0]) & (export_df['Year'] <= year_range[1])]
            
    st.write(f"**Previewing {len(export_df):,} rows:**")
    st.dataframe(export_df.head(), use_container_width=True)

    st.markdown("---")
    st.subheader("Download Options")
    col1, col2, col3 = st.columns(3)

    with col1:
        try:
            excel_bytes = generate_report(export_df)
            st.download_button(
                label="📥 Download Excel Report",
                data=excel_bytes,
                file_name="BI_Report.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            )
        except Exception as e:
            st.error(f"Could not generate Excel: {str(e)}")
            st.info("Install openpyxl: `pip install openpyxl`")

    with col2:
        safe_export_df = sanitize_dataframe(export_df)
        csv = safe_export_df.to_csv(index=False)
        st.download_button(
            label="📥 Download CSV",
            data=csv,
            file_name="processed_data.csv",
            mime="text/csv"
        )
        
    with col3:
        try:
            pdf_bytes = generate_pdf_report(export_df)
            st.download_button(
                label="📄 Download PDF Summary",
                data=pdf_bytes,
                file_name="BI_Summary.pdf",
                mime="application/pdf"
            )
        except Exception as e:
            st.error(f"Could not generate PDF: {str(e)}")
            st.info("Ensure fpdf2 is installed: `pip install fpdf2`")


if __name__ == "__main__":
    main()