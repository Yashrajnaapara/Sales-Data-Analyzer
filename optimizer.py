from pulp import LpMaximize, LpProblem, LpVariable, lpSum
import re


def resource_optimization(revenue_scores, risk_scores, total_budget=100, risk_weight=0.5):
    """
    Runs a linear programming optimization to allocate budget across entities.

    Args:
        revenue_scores: dict {entity_name: mean_revenue}
        risk_scores:    dict {entity_name: coefficient_of_variation}
        total_budget:   total investment budget (from UI slider)
        risk_weight:    weight applied to risk penalty (0 = ignore risk, 1 = max caution)

    Returns:
        list of dicts with 'entity', 'investment', 'expected_revenue' for each allocated entity
    """
    entities = list(revenue_scores.keys())

    # Sanitize entity names for PuLP (remove spaces and special characters)
    def sanitize(name):
        return re.sub(r'[^A-Za-z0-9_]', '_', str(name))

    sanitized_map = {sanitize(e): e for e in entities}
    sanitized_entities = list(sanitized_map.keys())

    # Build score maps with sanitized keys
    rev = {sanitize(e): revenue_scores[e] for e in entities}
    risk = {sanitize(e): risk_scores[e] for e in entities}

    # Handle NaN risk scores (entities with only 1 record have undefined std/CV)
    for k in sanitized_entities:
        if risk[k] != risk[k]:  # NaN check
            risk[k] = 0.0

    # LP Model
    model = LpProblem("Entity_Optimization", LpMaximize)

    # Decision Variables: investment per entity (0 to 10 units)
    x = LpVariable.dicts("investment", sanitized_entities, lowBound=0, upBound=10)

    # Objective: Maximize (revenue - risk_penalty) * investment
    model += lpSum(
        (rev[i] - risk_weight * risk[i]) * x[i]
        for i in sanitized_entities
    )

    # Constraint: total investment ≤ budget
    model += lpSum(x[i] for i in sanitized_entities) <= total_budget

    status = model.solve()

    results = []
    for s_name in sanitized_entities:
        inv = x[s_name].value()
        if inv and inv > 0.001:
            original_name = sanitized_map[s_name]
            results.append({
                'entity': original_name,
                'investment': round(inv, 4),
                'expected_revenue': rev[s_name] * inv
            })

    results.sort(key=lambda r: r['expected_revenue'], reverse=True)
    return results