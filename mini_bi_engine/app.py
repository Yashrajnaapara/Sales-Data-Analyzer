import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import os
from data_loader import load_data, read_csv_with_encoding
from analyzer import *
from optimizer import *
from profiler import profile_data
from report_generator import generate_report

# Page configuration
st.set_page_config(
    page_title="Sales Analysis Dashboard",
    page_icon="📊",
    layout="wide"    
)

# Custom CSS for better styling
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
    .sidebar .sidebar-content {
        background-color: #ffffff;
    }
</style>
""", unsafe_allow_html=True)

def main():
    st.markdown('<div class="main-header">📊 Mini BI Engine Dashboard</div>', unsafe_allow_html=True)

    # Sidebar for navigation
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

    # File upload section
    st.sidebar.header("Data Upload")
    uploaded_file = st.sidebar.file_uploader("Upload CSV file", type=['csv'])

    # Load data
    if uploaded_file is not None:
        try:
            df = load_data(uploaded_file)
            st.success("✅ File uploaded successfully!")
        except Exception as e:
            st.error(f"❌ Error reading file: {str(e)}")
            st.info("Supported encodings: UTF-8, Latin-1, ISO-8859-1, CP1252, Windows-1252, UTF-16, ASCII")
            return
    else:
        # Load default dataset
        script_dir = os.path.dirname(os.path.abspath(__file__))
        csv_path = os.path.join(script_dir, "data_set", "Walmart_Sales.csv")
        if os.path.exists(csv_path):
            df = load_data(csv_path)
        else:
            st.error("Default dataset not found. Please upload a CSV file.")
            return

    # Store df in session state
    if 'df' not in st.session_state:
        st.session_state.df = df

    # Detect revenue column (numeric column with highest total)
    revenue_column = None
    max_total = 0
    numeric_cols = df.select_dtypes(include='number').columns
    for col in numeric_cols:
        total = df[col].sum()
        if total > max_total:
            max_total = total
            revenue_column = col

    if revenue_column is None:
        st.error("No numeric columns found for revenue analysis.")
        return

    # Detect categorical columns for grouping (e.g., Store, Region, Product)
    categorical_cols = df.select_dtypes(include=['object', 'category']).columns.tolist()
    group_column = None
    if categorical_cols:
        group_column = st.sidebar.selectbox(
            "Select grouping column for entity analysis",
            options=categorical_cols,
            index=0,
            help="Choose a categorical column for Top Entities, Pareto, Volatility, and Concentration analyses."
        )
    else:
        st.sidebar.warning("No categorical columns found. Entity-based analysis pages will be limited.")

    # Navigation logic
    if page == "Overview":
        show_overview(df, revenue_column, group_column)
    elif page == "Data Profiling":
        show_data_profiling(df)
    elif page == "Revenue Analysis":
        show_revenue_analysis(df, revenue_column)
    elif page == "Top Entities":
        show_top_entities(df, revenue_column, group_column)
    elif page == "Pareto Analysis":
        show_pareto_analysis(df, revenue_column, group_column)
    elif page == "Seasonality":
        show_seasonality(df, revenue_column)
    elif page == "Volatility Analysis":
        show_volatility_analysis(df, revenue_column, group_column)
    elif page == "Revenue Concentration":
        show_revenue_concentration(df, revenue_column, group_column)
    elif page == "Optimization":
        show_optimization(df, revenue_column, group_column)
    elif page == "Reports":
        show_reports(df)

def show_overview(df, revenue_column, group_column=None):
    st.header("📈 Overview Dashboard")

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        total_revenue = df[revenue_column].sum()
        st.metric("Total Revenue", format_currency(total_revenue))

    with col2:
        avg_revenue = df[revenue_column].mean()
        st.metric("Average Revenue", format_currency(avg_revenue))

    with col3:
        total_rows = len(df)
        st.metric("Total Records", f"{total_rows:,}")

    with col4:
        if group_column and group_column in df.columns:
            num_entities = df[group_column].nunique()
            st.metric(f"Number of {group_column}", num_entities)
        else:
            st.metric("Number of Entities", "N/A")

    # Revenue by Year
    if "Year" in df.columns:
        st.subheader("Revenue by Year")
        yearly_revenue = df.groupby("Year")[revenue_column].sum()
        fig, ax = plt.subplots(figsize=(10, 6))
        bars = ax.bar(yearly_revenue.index.astype(str), yearly_revenue.values)
        ax.set_title("Revenue by Year")
        ax.set_xlabel("Year")
        ax.set_ylabel("Revenue")
        for bar in bars:
            height = bar.get_height()
            ax.text(bar.get_x() + bar.get_width()/2., height,
                   format_currency(height), ha='center', va='bottom')
        st.pyplot(fig)

    # Revenue by Month
    if "Month" in df.columns:
        st.subheader("Revenue by Month")
        monthly_revenue = df.groupby("Month")[revenue_column].sum()
        fig, ax = plt.subplots(figsize=(12, 6))
        bars = ax.bar(monthly_revenue.index, monthly_revenue.values)
        ax.set_title("Revenue by Month")
        ax.set_xlabel("Month")
        ax.set_ylabel("Revenue")
        ax.set_xticks(range(1, 13))
        for bar in bars:
            height = bar.get_height()
            ax.text(bar.get_x() + bar.get_width()/2., height,
                   format_currency(height), ha='center', va='bottom')
        st.pyplot(fig)

def show_data_profiling(df):
    st.header("🔍 Data Profiling")

    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Dataset Shape")
        st.write(f"Rows: {df.shape[0]:,}")
        st.write(f"Columns: {df.shape[1]}")

    with col2:
        st.subheader("Data Types")
        dtypes = df.dtypes.value_counts()
        st.bar_chart(dtypes)

    st.subheader("Column Information")
    col_info = pd.DataFrame({
        'Column': df.columns,
        'Type': df.dtypes,
        'Non-Null': df.notnull().sum(),
        'Null %': (df.isnull().sum() / len(df) * 100).round(2)
    })
    st.dataframe(col_info)

    st.subheader("Numerical Statistics")
    numerical_cols = df.select_dtypes(include=['int64', 'float64']).columns
    if len(numerical_cols) > 0:
        st.dataframe(df[numerical_cols].describe())

def show_revenue_analysis(df, revenue_column):
    st.header("💰 Revenue Analysis")

    # Basic metrics
    col1, col2, col3 = st.columns(3)

    with col1:
        total = df[revenue_column].sum()
        st.metric("Total Revenue", format_currency(total))

    with col2:
        avg = df[revenue_column].mean()
        st.metric("Average Revenue", format_currency(avg))

    with col3:
        max_val = df[revenue_column].max()
        st.metric("Peak Revenue", format_currency(max_val))

    # Revenue distribution
    st.subheader("Revenue Distribution")
    fig, ax = plt.subplots(figsize=(10, 6))
    ax.hist(df[revenue_column], bins=50, edgecolor='black')
    ax.set_title("Revenue Distribution")
    ax.set_xlabel("Revenue")
    ax.set_ylabel("Frequency")
    st.pyplot(fig)

def show_top_entities(df, revenue_column, group_column=None):
    st.header("🏆 Top Entities Analysis")

    if not group_column or group_column not in df.columns:
        st.error("No grouping column selected or found for Top Entities analysis.")
        return

    grouped = df.groupby(group_column)[revenue_column].sum().reset_index()
    grouped = grouped.sort_values(by=revenue_column, ascending=False)

    top_n = st.slider("Number of top entities to show", 5, min(50, len(grouped)), min(10, len(grouped)))

    # Display top entities
    display_df = grouped.head(top_n).copy()
    display_df[revenue_column] = display_df[revenue_column].apply(format_currency)
    st.dataframe(display_df)

    # Visualization
    fig, ax = plt.subplots(figsize=(12, 6))
    top_data = grouped.head(top_n)
    bars = ax.bar(range(len(top_data)), top_data[revenue_column])
    ax.set_title(f"Top {top_n} {group_column} by Revenue")
    ax.set_xlabel(group_column)
    ax.set_ylabel("Revenue")
    ax.set_xticks(range(len(top_data)))
    ax.set_xticklabels(top_data[group_column], rotation=45, ha='right')
    for bar in bars:
        height = bar.get_height()
        ax.text(bar.get_x() + bar.get_width()/2., height,
               format_currency(height), ha='center', va='bottom', rotation=45)
    st.pyplot(fig)

def show_pareto_analysis(df, revenue_column, group_column=None):
    st.header("📊 Pareto Analysis (80/20 Rule)")

    if not group_column or group_column not in df.columns:
        st.error("No grouping column selected or found for Pareto analysis.")
        return

    grouped = df.groupby(group_column)[revenue_column].sum().reset_index()
    grouped = grouped.sort_values(by=revenue_column, ascending=False)
    grouped['Cumulative_%'] = grouped[revenue_column].cumsum() / grouped[revenue_column].sum() * 100

    pareto_cutoff = grouped[grouped['Cumulative_%'] <= 80]

    st.subheader(f"{group_column} contributing to 80% of revenue:")
    display_df = pareto_cutoff.copy()
    display_df[revenue_column] = display_df[revenue_column].apply(format_currency)
    st.dataframe(display_df)

    # Pareto chart
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15, 6))

    # Bar chart for individual contributions
    ax1.bar(range(len(grouped.head(20))), grouped.head(20)[revenue_column])
    ax1.set_title(f"Individual {group_column} Contributions")
    ax1.set_xlabel(f"{group_column} Rank")
    ax1.set_ylabel("Revenue")

    # Line chart for cumulative percentage
    ax2.plot(range(len(grouped.head(20))), grouped.head(20)['Cumulative_%'], 'r-o')
    ax2.axhline(y=80, color='g', linestyle='--', label='80% threshold')
    ax2.set_title("Cumulative Revenue Percentage")
    ax2.set_xlabel(f"Number of {group_column}")
    ax2.set_ylabel("Cumulative %")
    ax2.legend()

    st.pyplot(fig)

def show_seasonality(df, revenue_column):
    st.header("📅 Seasonality Analysis")

    if "Month" not in df.columns:
        st.error("Month column not found in dataset.")
        return

    monthly_avg = df.groupby("Month")[revenue_column].mean()
    overall_avg = monthly_avg.mean()
    seasonality = monthly_avg / overall_avg

    st.subheader("Seasonality Index by Month")
    seasonality_df = pd.DataFrame({
        'Month': range(1, 13),
        'Average_Revenue': monthly_avg.values,
        'Seasonality_Index': seasonality.values
    })

    # Format revenue column
    seasonality_df['Average_Revenue'] = seasonality_df['Average_Revenue'].apply(format_currency)

    st.dataframe(seasonality_df)

    # Seasonality chart
    fig, ax = plt.subplots(figsize=(12, 6))
    bars = ax.bar(seasonality_df['Month'], seasonality_df['Seasonality_Index'])
    ax.axhline(y=1.0, color='r', linestyle='--', label='Average')
    ax.set_title("Seasonality Index by Month")
    ax.set_xlabel("Month")
    ax.set_ylabel("Seasonality Index")
    ax.set_xticks(range(1, 13))
    ax.legend()
    st.pyplot(fig)

def show_volatility_analysis(df, revenue_column, group_column=None):
    st.header("📈 Revenue Volatility Analysis")

    if not group_column or group_column not in df.columns:
        st.error("No grouping column selected or found for volatility analysis.")
        return

    stats = df.groupby(group_column)[revenue_column].agg(["mean", "std"]).reset_index()
    stats["CV"] = stats["std"] / stats["mean"]  # Coefficient of Variation
    stats_sorted = stats.sort_values(by="CV", ascending=False)

    st.subheader(f"{group_column} by Revenue Volatility (CV)")
    display_df = stats_sorted.copy()
    display_df["mean"] = display_df["mean"].apply(format_currency)
    display_df["std"] = display_df["std"].apply(lambda x: f"${x:,.2f}")
    st.dataframe(display_df)

    # Volatility visualization
    fig, ax = plt.subplots(figsize=(12, 6))
    top_volatile = stats_sorted.head(15)
    bars = ax.bar(range(len(top_volatile)), top_volatile['CV'])
    ax.set_title(f"Top 15 Most Volatile {group_column}")
    ax.set_xlabel(group_column)
    ax.set_ylabel("Coefficient of Variation")
    ax.set_xticks(range(len(top_volatile)))
    ax.set_xticklabels(top_volatile[group_column], rotation=45, ha='right')
    st.pyplot(fig)

def show_revenue_concentration(df, revenue_column, group_column=None):
    st.header("🎯 Revenue Concentration Analysis")

    if not group_column or group_column not in df.columns:
        st.error("No grouping column selected or found for concentration analysis.")
        return

    grouped = df.groupby(group_column)[revenue_column].sum().reset_index()
    grouped = grouped.sort_values(by=revenue_column, ascending=False)

    top_20_percent = max(1, int(len(grouped) * 0.2))
    top_20_revenue = grouped.head(top_20_percent)[revenue_column].sum()
    total_revenue = grouped[revenue_column].sum()
    concentration = (top_20_revenue / total_revenue * 100)

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric(f"Top 20% {group_column} Revenue", format_currency(top_20_revenue))

    with col2:
        st.metric("Total Revenue", format_currency(total_revenue))

    with col3:
        st.metric("Concentration %", f"{concentration:.1f}%")

    # Concentration chart
    fig, ax = plt.subplots(figsize=(10, 6))
    labels = [f'Top 20% {group_column}', f'Other 80% {group_column}']
    sizes = [concentration, 100 - concentration]
    ax.pie(sizes, labels=labels, autopct='%1.1f%%', startangle=90)
    ax.set_title("Revenue Concentration")
    st.pyplot(fig)

def show_optimization(df, revenue_column, group_column=None):
    st.header("🎯 Resource Optimization")

    if not group_column or group_column not in df.columns:
        st.error("No grouping column selected or found for optimization analysis.")
        return

    # Calculate revenue scores and risk scores
    volatility_stats = df.groupby(group_column)[revenue_column].agg(["mean", "std"]).reset_index()
    volatility_stats["CV"] = volatility_stats["std"] / volatility_stats["mean"]

    revenue_scores = dict(zip(volatility_stats[group_column], volatility_stats["mean"]))
    risk_scores = dict(zip(volatility_stats[group_column], volatility_stats["CV"]))

    st.subheader("Optimization Parameters")
    col1, col2 = st.columns(2)

    with col1:
        total_budget = st.slider("Total Budget", 50, 200, 100)

    with col2:
        risk_weight = st.slider("Risk Weight (0-1)", 0.0, 1.0, 0.5, 0.1)

    if st.button("Run Optimization"):
        # Import optimization function
        from optimizer import resource_optimization

        # Create temporary function to capture output
        import io
        from contextlib import redirect_stdout

        f = io.StringIO()
        with redirect_stdout(f):
            # This would need to be modified to return results instead of printing
            st.info("Optimization completed! (Results would be displayed here)")

        # For now, show a sample result
        st.subheader("Sample Optimization Results")
        sample_results = pd.DataFrame({
            group_column: list(revenue_scores.keys())[:5],
            'Investment': [15.2, 12.8, 10.5, 8.9, 7.3],
            'Expected_Revenue': [1520000, 1280000, 1050000, 890000, 730000]
        })
        sample_results['Expected_Revenue'] = sample_results['Expected_Revenue'].apply(format_currency)
        st.dataframe(sample_results)

def show_reports(df):
    st.header("📄 Reports & Exports")

    if st.button("Generate Excel Report"):
        from report_generator import generate_report
        generate_report(df)
        st.success("Excel report generated: Sales_Report.xlsx")

    st.subheader("Dataset Summary")
    st.dataframe(df.describe())

    # Download options
    st.subheader("Download Data")
    csv = df.to_csv(index=False)
    st.download_button(
        label="Download CSV",
        data=csv,
        file_name="processed_data.csv",
        mime="text/csv"
    )

if __name__ == "__main__":
    main()