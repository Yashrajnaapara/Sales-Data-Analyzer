from pulp import LpMaximize, LpProblem, LpVariable, lpSum

def format_currency(amount):
    """Format large numbers in millions (M) or billions (B)"""
    if abs(amount) >= 1e9:
        return f"${amount/1e9:.2f}B"
    elif abs(amount) >= 1e6:
        return f"${amount/1e6:.2f}M"
    else:
        return f"${amount:,.2f}"

def resource_optimization(revenue_scores, risk_scores):

    stores = list(revenue_scores.keys())

    # Model
    model = LpProblem("Store_Optimization", LpMaximize)

    # Decision Variables
    x = LpVariable.dicts("investment", stores, lowBound=0, upBound=10)

    # PARAMETERS
    TOTAL_BUDGET = 100
    RISK_WEIGHT = 0.5   # 🔥 tune this

    # Objective Function (Revenue - Risk)
    model += lpSum([
        (revenue_scores[i] - RISK_WEIGHT * risk_scores[i]) * x[i]
        for i in stores
    ])

    # Constraint: Budget
    model += lpSum([x[i] for i in stores]) <= TOTAL_BUDGET

    # Solve
    model.solve()

    print("\n===== OPTIMIZATION RESULT =====")
    total_investment = 0
    for i in stores:
        if x[i].value() > 0:
            investment = x[i].value()
            revenue = revenue_scores[i] * investment
            print(f"{i}: Investment={format_currency(investment)}, Expected Revenue={format_currency(revenue)}")
            total_investment += investment
    print(f"\nTotal Investment: {format_currency(total_investment)}")
    print("===============================")