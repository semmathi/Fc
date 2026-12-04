
from functools import reduce


# 1. Callable class for discount rules

class DiscountRule:
    def __init__(self, name, discount):
        self.name = name
        self.discount = discount

    def __call__(self, fee):
        return fee - (fee * self.discount / 100)


early_bird = DiscountRule("Early Bird", 10)
sibling = DiscountRule("Sibling", 5)
scholarship = DiscountRule("Scholarship", 20)


# 2. Chain discounts using reduce()

discounts = [early_bird, sibling, scholarship]

fee = 10000

final_fee = reduce(lambda amount, rule: rule(amount), discounts, fee)

print("Original Fee:", fee)
print("Final Fee:", final_fee)

for rule in discounts:
    fee = rule(fee)
    print(rule.name, ":", fee)


# 3. Convert loops and if statements into lambda and comprehensions

students = [
    ("Arun", 10000),
    ("Bala", 15000),
    ("Charan", 8000),
    ("Divya", 20000)
]


def original_fee(students):
    result = []
    for name, fee in students:
        if fee > 10000:
            result.append((name, fee * 0.9))
        else:
            result.append((name, fee))
    return result


refactored_fee = lambda students: [
    (name, fee * 0.9 if fee > 10000 else fee)
    for name, fee in students
]

print("Original:", original_fee(students))
print("Refactored:", refactored_fee(students))


# 4. Bound methods and constructor references as callables

class Student:
    def __init__(self, name, fee):
        self.name = name
        self.fee = fee

    def get_fee(self):
        return self.fee

    def display(self):
        return f"{self.name}: {self.fee}"


student_data = [
    ("Arun", 10000),
    ("Bala", 15000),
    ("Charan", 8000)
]

student_objects = list(map(lambda x: Student(*x), student_data))

sorted_students = sorted(student_objects, key=Student.get_fee)

print("Sorted Students:")
for student in sorted_students:
    print(student.display())


calculator = DiscountRule("Discount", 10)

discount_values = list(map(calculator, [10000, 15000, 20000]))

print("Discounted Fees:", discount_values)


dispatch = {
    "early_bird": early_bird,
    "sibling": sibling,
    "scholarship": scholarship
}

print("Dispatch Result:", dispatch["early_bird"](10000))


# 5. Closure late-binding problem and its fix

functions = []

for i in range(3):
    functions.append(lambda: i)

print("Late Binding:", [fn() for fn in functions])


fixed_functions = []

for i in range(3):
    fixed_functions.append(lambda i=i: i)

print("Fixed Binding:", [fn() for fn in fixed_functions])


# Unit test assertions

assert early_bird(10000) == 9000
assert sibling(10000) == 9500
assert scholarship(10000) == 8000
assert final_fee == 6840
assert original_fee(students) == refactored_fee(students)
assert [fn() for fn in fixed_functions] == [0, 1, 2]

print("All test cases passed!")
