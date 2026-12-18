
import pytest

from discount_service import (
    calculate_discount,
    discount_audit_log
)


# Automatically reset shared state before every test
@pytest.fixture(autouse=True)
def reset_discount_state():
    discount_audit_log.clear()
    yield
    discount_audit_log.clear()


# 1. Reproduce the reported defect
def test_coupon_and_loyalty_discount_respect_cap():
    result = calculate_discount(
        order_amount=1000,
        coupon_percent=20,
        loyalty_percent=10
    )

    assert result["discount"] == 250
    assert result["final_amount"] == 750


# 2. Coupon-only discount
def test_coupon_discount_only():
    result = calculate_discount(1000, coupon_percent=20)

    assert result["discount"] == 200
    assert result["final_amount"] == 800


# 3. Loyalty-only discount
def test_loyalty_discount_only():
    result = calculate_discount(1000, loyalty_percent=10)

    assert result["discount"] == 100
    assert result["final_amount"] == 900


# 4. Discount exactly at cap
def test_discount_exactly_at_cap():
    result = calculate_discount(
        1000,
        coupon_percent=15,
        loyalty_percent=10
    )

    assert result["discount"] == 250
    assert result["final_amount"] == 750


# 5. Discount below cap
def test_discount_below_cap():
    result = calculate_discount(
        1000,
        coupon_percent=10,
        loyalty_percent=5
    )

    assert result["discount"] == 150
    assert result["final_amount"] == 850


# 6. Discount above cap
def test_discount_above_cap():
    result = calculate_discount(
        1000,
        coupon_percent=30,
        loyalty_percent=20
    )

    assert result["discount"] == 250
    assert result["final_amount"] == 750


# 7. Zero discount
def test_zero_discount():
    result = calculate_discount(1000)

    assert result["discount"] == 0
    assert result["final_amount"] == 1000


# 8. Parameterized discount boundary tests
@pytest.mark.parametrize(
    "coupon, loyalty, expected_discount",
    [
        (0, 0, 0),
        (10, 5, 150),
        (15, 10, 250),
        (20, 10, 250),
        (25, 0, 250),
        (30, 20, 250)
    ]
)
def test_discount_combinations(coupon, loyalty, expected_discount):
    result = calculate_discount(1000, coupon, loyalty)

    assert result["discount"] == expected_discount


# 9. Invalid order amounts
@pytest.mark.parametrize("amount", [0, -100])
def test_invalid_order_amount(amount):
    with pytest.raises(ValueError):
        calculate_discount(amount)


# 10. Invalid order amount type
@pytest.mark.parametrize("amount", ["1000", None, True])
def test_invalid_order_amount_type(amount):
    with pytest.raises(ValueError):
        calculate_discount(amount)


# 11. Invalid coupon percentage
@pytest.mark.parametrize("coupon", [-1, 101, "20"])
def test_invalid_coupon(coupon):
    with pytest.raises(ValueError):
        calculate_discount(1000, coupon_percent=coupon)


# 12. Invalid loyalty percentage
@pytest.mark.parametrize("loyalty", [-1, 101, "10"])
def test_invalid_loyalty(loyalty):
    with pytest.raises(ValueError):
        calculate_discount(1000, loyalty_percent=loyalty)


# 13. Shared state is isolated between tests
def test_discount_audit_log_records_calculation():
    calculate_discount(1000, coupon_percent=10)

    assert discount_audit_log == [100]


def test_discount_audit_log_starts_empty():
    assert discount_audit_log == []
