import os
from data_loader import load_data
from profiler import profile_data
from analyzer import analyze_data,profile_dataset,correlation_analysis,rank_entities,top_entities_analysis,pareto_analysis,seasonality_index,revenue_concentration,revenue_volatility
from optimizer import resource_optimization
from report_generator import generate_report
def main():
    
    script_dir = os.path.dirname(os.path.abspath(__file__))
    csv_path = os.path.join(script_dir, "data_set", "Walmart_Sales.csv")
    df = load_data(csv_path)
    revenue_column = analyze_data(df)
    profile_data(df)
    generate_report(df)
    numerical_cols,categorical_cols = profile_dataset(df)
    correlation_analysis(df,numerical_cols)
    grouped = top_entities_analysis(df,"Store", revenue_column)
    grouped = rank_entities(grouped,revenue_column)
    grouped = pareto_analysis(grouped,revenue_column)
    seasonality = seasonality_index(df, revenue_column)
    volatility_stats = revenue_volatility(df, "Store", revenue_column)
    concentration_score = revenue_concentration(grouped, revenue_column)
    revenue_scores = dict(
    zip(volatility_stats["Store"], volatility_stats["mean"])
    )

    risk_scores = dict(
    zip(volatility_stats["Store"], volatility_stats["CV"])
    )
    resource_optimization(revenue_scores, risk_scores)
    

if __name__ == "__main__":
    main()
