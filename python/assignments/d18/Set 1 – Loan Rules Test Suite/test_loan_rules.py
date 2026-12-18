
import os
import pytest

from loan_rules import check_eligibility


# Function-scoped fixture: fresh applicant data for each test
@pytest.fixture(scope="function")
def valid_applicant():
    return {
        "age": 30,
        "income": 50000,
        "emi": 15000,
        "credit_score": 780,
        "employment_type": "Salaried",
        "existing_loans": 1
    }


# Module-scoped fixture: created once and reused in this module
@pytest.fixture(scope="module")
def module_applicant():
    return {
        "age": 35,
        "income": 60000,
        "emi": 20000,
        "credit_score": 720,
        "employment_type": "Self-employed",
        "existing_loans": 0
    }


# 1. Smoke test: basic approval
@pytest.mark.smoke
def test_valid_applicant_approved(valid_applicant):
    result = check_eligibility(**valid_applicant)
    assert result == "Approved - Excellent credit score"


# 2. Age negative test
@pytest.mark.regression
@pytest.mark.parametrize("age", [18, 20, 61, 70])
def test_invalid_age(age, valid_applicant):
    valid_applicant["age"] = age
    assert check_eligibility(**valid_applicant) == "Rejected - Age criteria not met"


# 3. Age boundary test
@pytest.mark.parametrize("age", [21, 60])
def test_age_boundary(age, valid_applicant):
    valid_applicant["age"] = age
    assert check_eligibility(**valid_applicant) == "Approved - Excellent credit score"


# 4. Invalid income
@pytest.mark.regression
@pytest.mark.parametrize("income", [0, -1000])
def test_invalid_income(income, valid_applicant):
    valid_applicant["income"] = income
    assert check_eligibility(**valid_applicant) == "Rejected - Invalid income"


# 5. EMI greater than 50%
def test_high_emi_rejected(valid_applicant):
    valid_applicant["emi"] = 26000
    assert check_eligibility(**valid_applicant) == "Rejected - High EMI burden"


# 6. EMI exactly at 50% boundary
def test_emi_boundary_accepted(valid_applicant):
    valid_applicant["emi"] = 25000
    assert check_eligibility(**valid_applicant) == "Approved - Excellent credit score"


# 7. Credit score bands
@pytest.mark.parametrize(
    "score, expected",
    [
        (300, "Rejected - Poor credit score"),
        (649, "Rejected - Poor credit score"),
        (650, "Approved - Average credit score"),
        (699, "Approved - Average credit score"),
        (700, "Approved - Good credit score"),
        (749, "Approved - Good credit score"),
        (750, "Approved - Excellent credit score"),
        (900, "Approved - Excellent credit score")
    ]
)
def test_credit_score_bands(score, expected, valid_applicant):
    valid_applicant["credit_score"] = score
    assert check_eligibility(**valid_applicant) == expected


# 8. Invalid credit score
@pytest.mark.parametrize("score", [299, 901])
def test_invalid_credit_score(score, valid_applicant):
    valid_applicant["credit_score"] = score
    assert check_eligibility(**valid_applicant) == "Rejected - Invalid credit score"


# 9. Employment types
@pytest.mark.parametrize("employment", ["Salaried", "Self-employed"])
def test_valid_employment(employment, valid_applicant):
    valid_applicant["employment_type"] = employment
    assert check_eligibility(**valid_applicant) == "Approved - Excellent credit score"


def test_invalid_employment(valid_applicant):
    valid_applicant["employment_type"] = "Student"
    assert check_eligibility(**valid_applicant) == "Rejected - Employment type not accepted"


# 10. Existing loan count
@pytest.mark.parametrize("count", [0, 1, 2])
def test_valid_loan_count(count, valid_applicant):
    valid_applicant["existing_loans"] = count
    assert check_eligibility(**valid_applicant) == "Approved - Excellent credit score"


def test_exceeded_loan_limit(valid_applicant):
    valid_applicant["existing_loans"] = 3
    assert check_eligibility(**valid_applicant) == "Rejected - Existing loan limit exceeded"


# 11. Invalid loan count
def test_negative_loan_count(valid_applicant):
    valid_applicant["existing_loans"] = -1
    assert check_eligibility(**valid_applicant) == "Rejected - Invalid loan count"


# 12. Invalid input raises exception
@pytest.mark.parametrize(
    "field, value",
    [
        ("age", "thirty"),
        ("income", "50000"),
        ("emi", "15000"),
        ("credit_score", "780"),
        ("employment_type", 123),
        ("existing_loans", "one")
    ]
)
def test_invalid_input_raises_value_error(field, value, valid_applicant):
    valid_applicant[field] = value

    with pytest.raises(ValueError):
        check_eligibility(**valid_applicant)


# 13. Negative EMI raises exception
def test_negative_emi_raises_error(valid_applicant):
    valid_applicant["emi"] = -100
    with pytest.raises(ValueError):
        check_eligibility(**valid_applicant)


# 14. Module fixture test
@pytest.mark.regression
def test_module_applicant_approved(module_applicant):
    result = check_eligibility(**module_applicant)
    assert result == "Approved - Good credit score"


# 15. Conditional skip
@pytest.mark.skipif(
    os.getenv("RUN_EXTERNAL_TESTS") != "1",
    reason="Enable RUN_EXTERNAL_TESTS=1 to run this optional external test"
)
def test_external_environment_check():
    assert os.getenv("RUN_EXTERNAL_TESTS") == "1"
