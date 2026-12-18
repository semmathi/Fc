
def check_eligibility(
    age: int,
    income: float,
    emi: float,
    credit_score: int,
    employment_type: str,
    existing_loans: int
) -> str:

    # Input validation
    if type(age) is not int:
        raise ValueError("Age must be an integer")

    if type(income) not in (int, float) or isinstance(income, bool):
        raise ValueError("Income must be numeric")

    if type(emi) not in (int, float) or isinstance(emi, bool):
        raise ValueError("EMI must be numeric")

    if type(credit_score) is not int:
        raise ValueError("Credit score must be an integer")

    if not isinstance(employment_type, str):
        raise ValueError("Employment type must be a string")

    if type(existing_loans) is not int:
        raise ValueError("Existing loan count must be an integer")

    if emi < 0:
        raise ValueError("EMI cannot be negative")

    # Rule 1: Age
    if not 21 <= age <= 60:
        return "Rejected - Age criteria not met"

    # Rule 2: Income
    if income <= 0:
        return "Rejected - Invalid income"

    # Rule 3: EMI burden
    if emi / income > 0.50:
        return "Rejected - High EMI burden"

    # Rule 4: Credit score
    if not 300 <= credit_score <= 900:
        return "Rejected - Invalid credit score"

    if credit_score < 650:
        return "Rejected - Poor credit score"
    elif credit_score < 700:
        credit_band = "Average"
    elif credit_score < 750:
        credit_band = "Good"
    else:
        credit_band = "Excellent"

    # Rule 5: Employment
    if employment_type not in ("Salaried", "Self-employed"):
        return "Rejected - Employment type not accepted"

    # Rule 6: Existing loans
    if not 0 <= existing_loans <= 2:
        return "Rejected - Invalid loan count"

    return f"Approved - {credit_band} credit score"
