
discount_audit_log = []

MAX_DISCOUNT_PERCENT = 25


def calculate_discount(order_amount, coupon_percent=0, loyalty_percent=0):
    if not isinstance(order_amount, (int, float)) or isinstance(order_amount, bool):
        raise ValueError("Order amount must be numeric")

    if order_amount <= 0:
        raise ValueError("Order amount must be positive")

    for discount in (coupon_percent, loyalty_percent):
        if not isinstance(discount, (int, float)) or isinstance(discount, bool):
            raise ValueError("Discount must be numeric")
        if not 0 <= discount <= 100:
            raise ValueError("Discount must be between 0 and 100")

    # Calculate both discounts from the original order amount.
    combined_percent = coupon_percent + loyalty_percent

    # Apply the maximum discount cap.
    applied_percent = min(combined_percent, MAX_DISCOUNT_PERCENT)

    total_discount = order_amount * applied_percent / 100
    final_amount = order_amount - total_discount

    discount_audit_log.append(total_discount)

    return {
        "discount": round(total_discount, 2),
        "final_amount": round(final_amount, 2)
    }
