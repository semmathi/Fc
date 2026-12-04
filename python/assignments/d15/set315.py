
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo
from typing import Optional


# 1. Calculate due date and overdue days

def calculate_due_date(invoice_date):
    return invoice_date + timedelta(days=30)


def overdue_days(due_date, current_date):
    return max((current_date - due_date).days, 0)


invoice_date = date(2026, 11, 1)
current_date = date(2026, 12, 10)

due_date = calculate_due_date(invoice_date)
overdue = overdue_days(due_date, current_date)

print("Due Date:", due_date)
print("Overdue Days:", overdue)


# 2. Convert timestamps using zoneinfo

utc_time = datetime(2026, 12, 4, 10, 30, tzinfo=ZoneInfo("UTC"))

india_time = utc_time.astimezone(ZoneInfo("Asia/Kolkata"))
new_york_time = utc_time.astimezone(ZoneInfo("America/New_York"))

print("UTC:", utc_time)
print("India:", india_time)
print("New York:", new_york_time)

naive_time = datetime(2026, 12, 4, 10, 30)

aware_time = datetime(
    2026, 12, 4, 10, 30,
    tzinfo=ZoneInfo("Asia/Kolkata")
)

print("Naive:", naive_time)
print("Aware:", aware_time)


# 3. Find next working day excluding weekends and holidays

def next_working_day(current_date, holidays):
    next_day = current_date + timedelta(days=1)

    while next_day.weekday() >= 5 or next_day in holidays:
        next_day += timedelta(days=1)

    return next_day


holidays = [
    date(2026, 12, 7),
    date(2026, 12, 8)
]

working_day = next_working_day(date(2026, 12, 4), holidays)

print("Next Working Day:", working_day)


# 4. Handle missing invoices using Optional and guard clause

class Invoice:
    def __init__(self, invoice_id, amount, due_date):
        self.invoice_id = invoice_id
        self.amount = amount
        self.due_date = due_date

    def __repr__(self):
        return f"Invoice({self.invoice_id}, {self.amount}, {self.due_date})"


invoices = [
    Invoice(101, 5000, date(2026, 11, 1)),
    Invoice(102, 8000, date(2026, 12, 1)),
    Invoice(103, 3000, date(2026, 10, 15)),
    Invoice(104, 10000, date(2026, 12, 20)),
    Invoice(105, 6000, date(2026, 11, 15))
]


def find_invoice(invoice_id) -> Optional[Invoice]:
    for invoice in invoices:
        if invoice.invoice_id == invoice_id:
            return invoice

    return None


invoice = find_invoice(102)

if invoice is None:
    print("Invoice not found")
else:
    print("Invoice found:", invoice)


# 5. Sort overdue invoices by overdue days and amount

today = date(2026, 12, 4)

overdue_invoices = [
    invoice for invoice in invoices
    if invoice.due_date < today
]

sorted_invoices = sorted(
    overdue_invoices,
    key=lambda x: (
        (today - x.due_date).days,
        x.amount
    ),
    reverse=True
)

print("Overdue Invoices:")

for invoice in sorted_invoices:
    days = (today - invoice.due_date).days
    print(invoice.invoice_id, invoice.amount, days)


# Test cases

assert calculate_due_date(date(2026, 11, 1)) == date(2026, 12, 1)
assert overdue_days(date(2026, 12, 1), date(2026, 12, 4)) == 3
assert overdue_days(date(2026, 12, 4), date(2026, 12, 4)) == 0
assert next_working_day(date(2026, 12, 4), holidays) == date(2026, 12, 9)
assert find_invoice(101) is not None
assert find_invoice(999) is None
assert len(overdue_invoices) == 3

print("All test cases passed!")
