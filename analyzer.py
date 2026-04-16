import matplotlib.pyplot as plt

def format_currency(amount, symbol="$"):
    """Format large numbers in millions (M) or billions (B)"""
    if abs(amount) >= 1e9:
        return f"{symbol}{amount/1e9:.2f}B"
    elif abs(amount) >= 1e6:
        return f"{symbol}{amount/1e6:.2f}M"
    else:
        return f"{symbol}{amount:,.2f}"

def analyze_data(df):
    # Select numeric columns
    numeric_cols = df.select_dtypes(include = 'number').columns
    if len(numeric_cols) == 0:
        print("No numeric coloums found.")
        return
    # assume revvenue column = numeric column with highest total
    revenue_column = None
    max_total = 0
    for col in numeric_cols:
        total = df[col].sum()
        if total > max_total:
            max_total = total
            revenue_column = col

    print(f"\nDetected Revenue Column: {revenue_column}")

    total_revenue = df[revenue_column].sum()
    avg_revenue = df[revenue_column].mean()

    print(f"\nTotal Sales: {format_currency(total_revenue)}")
    print(f"Average Sales: {format_currency(avg_revenue)}")
    # Initialize variables for business summary
    yearly_sales = None
    monthly_sales = None
    
    # Revenue by Year
    if "Year" in df.columns:
        yearly_sales = df.groupby("Year")[revenue_column].sum()
        print("\nRevenue by Year:")
        for year, revenue in yearly_sales.items():
            print(f"{year}: {format_currency(revenue)}")

    # Revenue by Month
    if "Month" in df.columns:
        monthly_sales = df.groupby("Month")[revenue_column].sum()
        print("\nRevenue by Month:")
        for month, revenue in monthly_sales.items():
            print(f"Month {month}: {format_currency(revenue)}")

    # visualization
    if yearly_sales is not None:
        plt.figure()
        yearly_sales.plot(kind="line")
        plt.title("Revenue by Year")
        plt.xlabel("Year")
        plt.ylabel("Revenue")
        plt.savefig("revenue_by_year.png")
        plt.close()
    
    if monthly_sales is not None:
        plt.figure()
        monthly_sales.plot(kind="bar")
        plt.title("Revenue by Month")
        plt.xlabel("Month")
        plt.ylabel("Revenue")
        plt.savefig("revenue_by_month.png")
        plt.close()

    # business summary
    print("\n===== BUSINESS SUMMARY =====")
    print("Total Rows:",len(df))
    print("Revenue Column:",revenue_column)
    print("Total Revenue:",format_currency(total_revenue))
    print("Average Revenue:",format_currency(avg_revenue))

    if yearly_sales is not None:
        top_year = yearly_sales.idxmax()
        print("Top Revenue Year:", top_year)

    if monthly_sales is not None:
        top_month = monthly_sales.idxmax()
        print("Top Revenue Month:", top_month)

    print("============================\n")

    return revenue_column 

def profile_dataset(df):
    print("\n ===== DATASET PROFILE =====")

    numerical_cols = df.select_dtypes(include = ['int64','float64']).columns.tolist()
    categorical_cols = df.select_dtypes(include = ['object']).columns.tolist()

    print("Numerical Columns:",numerical_cols)
    print("Cateforical Columns:",categorical_cols)

    print("\nBasic Statistics:")
    print(df[numerical_cols].describe())
    print("=======================================\n")
    return numerical_cols,categorical_cols
def correlation_analysis(df,numerical_cols):
    print("\n====CORRELATION MATRIX ====")
    corr = df[numerical_cols].corr()
    print(corr)
    print("================================\n")
def top_entities_analysis(df,group_col,revenue_col,top_n=5):
    print("\n===== TOP ENTITY ANALYSIS =====")

    grouped = df.groupby(group_col)[revenue_col].sum().reset_index()
    grouped = grouped.sort_values(by=revenue_col,ascending=False)
    total_revenue = grouped[revenue_col].sum()
    grouped["Contribution_%"] = (grouped[revenue_col]/total_revenue*100)
    # Format revenue column for display
    display_grouped = grouped.copy()
    display_grouped[revenue_col] = display_grouped[revenue_col].apply(format_currency)
    print(display_grouped.head(top_n))
    print("=======================\n")
    return grouped
def pareto_analysis(grouped_df,revenue_col):
    print("\n===== PARETO ANALYSIS =====")
    grouped_df["Cumulative_%"] = grouped_df[revenue_col].cumsum()/grouped_df[revenue_col].sum()*100
    pareto_cutoff = grouped_df[grouped_df["Cumulative_%"]<= 80]
    print("Entities contributing to 80% revenue:")
    # Format revenue column for display
    display_pareto = pareto_cutoff.copy()
    display_pareto[revenue_col] = display_pareto[revenue_col].apply(format_currency)
    print(display_pareto)
    print("===========================\n")
    return grouped_df

def rank_entities(grouped_df,revenue_col):
    grouped_df["Rank"] = grouped_df[revenue_col].rank(ascending = False, method = "dense")
    return grouped_df
def seasonality_index(df,revenue_col):
    print("\n ===== SEASONALITY INDEX =====")
    if "Month" not in df.columns:
        print("Month column not found. Skipping seasonality analysis.")
        print("===============================\n")
        return None
    monthly = df.groupby("Month")[revenue_col].mean()
    overall_avg = monthly.mean()
    seasonality = monthly/overall_avg
    seasonality_df = seasonality.reset_index()
    seasonality_df.columns = ["Month","Seasonality_Index"]
    print(seasonality_df)
    print("===============================\n")
    return seasonality_df

def revenue_volatility(df, group_col, revenue_col):

    print("\n===== REVENUE VOLATILITY =====")

    stats = df.groupby(group_col)[revenue_col].agg(["mean","std"]).reset_index()

    # Coefficient of Variation
    stats["CV"] = stats["std"] / stats["mean"]

    stats_sorted = stats.sort_values(by="CV", ascending=False)

    # Format mean and std columns for display
    display_stats = stats_sorted.copy()
    display_stats["mean"] = display_stats["mean"].apply(format_currency)
    display_stats["std"] = display_stats["std"].apply(lambda x: format_currency(x))
    print(display_stats)

    print("================================\n")

    return stats_sorted

def revenue_concentration(grouped_df, revenue_col):
    print("\n===== REVENUE CONCENTRATION =====")

    top_20_percent = int(len(grouped_df) * 0.2)
    top_20_revenue = grouped_df.head(top_20_percent)[revenue_col].sum()
    total_revenue = grouped_df[revenue_col].sum()

    concentration = (top_20_revenue / total_revenue * 100)

    print(f"Top 20% entities contribute: {format_currency(top_20_revenue)} ({concentration:.2f}%) of total {format_currency(total_revenue)}")

    print("================================\n")

    return concentration