
from dataclasses import dataclass
from datetime import date
from functools import reduce, partial
from typing import Optional

@dataclass
class Order:
    order_id: int
    amount: float
    pincode: str
    quantity: int
    stock: int
    coupon_expiry: date
    payment_mode: str
    state: str


# 1. Validation rules

v_amount = lambda x: x.amount > 0
v_pincode = lambda x: len(x.pincode) == 6 and x.pincode.isdigit()
stock_available = lambda x: x.quantity <= x.stock
not_expired_coupon = lambda x: x.coupon_expiry >= date.today()
payment_allowed = lambda x: x.payment_mode in ['UPI', 'CARD', 'COD']


# 2. AND, OR and NOT helpers

def and_(*functions):
    return lambda x: all(fn(x) for fn in functions)

def or_(*functions):
    return lambda x: any(fn(x) for fn in functions)

def negate(function):
    return lambda x: not function(x)


validate_order = and_(
    v_amount, v_pincode, stock_available,
    not_expired_coupon, payment_allowed
)


orders = [
    Order(1, 1000, "600001", 2, 5, date(2027, 5, 1), "UPI", "Tamil Nadu"),
    Order(2, 2000, "600002", 3, 5, date(2027, 6, 1), "CARD", "Karnataka"),
    Order(3, -500, "600003", 1, 5, date(2027, 5, 1), "COD", "Maharashtra"),
    Order(4, 1500, "123", 1, 5, date(2027, 5, 1), "UPI", "Tamil Nadu"),
    Order(5, 3000, "600005", 8, 5, date(2027, 5, 1), "CARD", "Karnataka"),
    Order(6, 2500, "600006", 2, 5, date(2024, 1, 1), "UPI", "Maharashtra"),
    Order(7, 4000, "600007", 2, 5, date(2027, 5, 1), "BITCOIN", "Tamil Nadu"),
    Order(8, 5000, "600008", 1, 5, date(2027, 8, 1), "UPI", "Karnataka"),
    Order(9, 1200, "600009", 1, 3, date(2027, 5, 1), "COD", "Maharashtra"),
    Order(10, 1800, "600010", 2, 5, date(2027, 5, 1), "CARD", "Tamil Nadu")
]


valid_order = list(filter(validate_order, orders))

print("Valid orders are:")
for order in valid_order:
    print(order)


# 3. map() and reduce() for total and highest order value

amounts = list(map(lambda x: x.amount, valid_order))

total = reduce(lambda x, y: x + y, amounts, 0)

highest = reduce(lambda x, y: max(x, y), amounts, 0)

print("Total order value:", total)
print("Highest order value:", highest)


# 4. partial() for state-wise tax calculation

def cal_tax(amount, rate):
    return amount * rate / 100

tn_tax = partial(cal_tax, rate=5)
ka_tax = partial(cal_tax, rate=8)
mh_tax = partial(cal_tax, rate=10)

tax_calculators = {
    "Tamil Nadu": tn_tax,
    "Karnataka": ka_tax,
    "Maharashtra": mh_tax
}

print("State wise tax:")
for s, c in tax_calculators.items():
    print(s, ":", c(1000))


def cal_pay(order):
    calculator = tax_calculators[order.state]
    tax = calculator(order.amount)
    return order.amount + tax


payable_amounts = list(map(cal_pay, valid_order))

total_payable = reduce(
    lambda x, y: x + y,
    payable_amounts,
    0
)

print("Total payable amount:", total_payable)


# 5. None handling using guard clause and walrus operator

def find_order_by_id(order_id) -> Optional[Order]:
    for order in orders:
        if order.order_id == order_id:
            return order
    return None


if (order := find_order_by_id(8)) is not None:
    print("Order found:", order)
else:
    print("Order not found")


if (order := find_order_by_id(100)) is not None:
    print("Order found:", order)
else:
    print("Order not found")
