
import csv
from collections import Counter, defaultdict


# 1. Read CSV and handle exceptions

class InvalidAmountError(Exception):
    pass


def read_payments(filename):
    payments = []

    with open(filename, "r", newline="") as file:
        reader = csv.DictReader(file)

        for row in reader:
            try:
                amount = float(row["amount"])

                if amount <= 0:
                    raise InvalidAmountError("Amount must be positive")

                payment = {
                    "payment_id": int(row["payment_id"]),
                    "amount": amount,
                    "payment_mode": row["payment_mode"]
                }

                payments.append(payment)

            except ValueError as e:
                print("Value Error:", e)

            except KeyError as e:
                print("Key Error:", e)

            except InvalidAmountError as e:
                print("Invalid Amount:", e)

    return payments


# 2. Context manager for audit log

class AuditLog:
    def __init__(self, filename):
        self.filename = filename

    def __enter__(self):
        self.file = open(self.filename, "a")
        self.file.write("Payment processing started\n")
        return self.file

    def __exit__(self, exc_type, exc_value, traceback):
        self.file.write("Payment processing completed\n")
        self.file.close()
        return False


with AuditLog("audit.log") as log:
    log.write("Payments are being processed\n")


# 3. Custom exception hierarchy

class PaymentError(Exception):
    pass


class ValidationError(PaymentError):
    pass


class ReconciliationError(PaymentError):
    pass


def validate_payment(amount):
    if amount <= 0:
        raise ValidationError("Invalid payment amount")

    return True


try:
    validate_payment(-500)

except ValidationError as e:
    print("Validation Error:", e)

except ReconciliationError as e:
    print("Reconciliation Error:", e)

except PaymentError as e:
    print("Payment Error:", e)


# 4. Handle bare except and swallowed exceptions

def calculate_payment(amount):
    try:
        return float(amount)

    except (ValueError, TypeError) as e:
        print("Payment calculation failed:", e)
        raise


try:
    calculate_payment("abc")

except ValueError:
    print("Invalid payment value handled")


# 5. Comprehensions and Counter for error summary

payments = read_payments("payments.csv")

error_types = [
    "ValueError",
    "KeyError",
    "InvalidAmountError",
    "ValueError",
    "InvalidAmountError"
]

error_summary = Counter(error_types)

total_by_mode = defaultdict(float)

for payment in payments:
    total_by_mode[payment["payment_mode"]] += payment["amount"]

print("Error Summary:", dict(error_summary))
print("Total by Payment Mode:", dict(total_by_mode))
print("Total Valid Payments:", len(payments))
