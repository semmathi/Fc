
from collections import defaultdict, Counter
from itertools import groupby
from statistics import mean


# 1. Six analytics functions

class DataQualityError(Exception):
    pass


sales = [
    {"region": "South", "city": "Chennai", "category": "Electronics", "customer": "Arun", "price": 1000, "quantity": 2, "month": "Jan"},
    {"region": "South", "city": "Chennai", "category": "Clothing", "customer": "Bala", "price": 500, "quantity": 3, "month": "Jan"},
    {"region": "North", "city": "Delhi", "category": "Electronics", "customer": "Arun", "price": 2000, "quantity": 1, "month": "Feb"},
    {"region": "South", "city": "Madurai", "category": "Clothing", "customer": "Divya", "price": 800, "quantity": 2, "month": "Feb"},
    {"region": "North", "city": "Delhi", "category": "Furniture", "customer": "Charan", "price": 5000, "quantity": 1, "month": "Mar"},
    {"region": "South", "city": "Chennai", "category": "Electronics", "customer": "Bala", "price": 1500, "quantity": 2, "month": "Mar"},
    {"region": "North", "city": "Delhi", "category": "Clothing", "customer": "Arun", "price": 700, "quantity": 4, "month": "Mar"},
    {"region": "South", "city": "Madurai", "category": "Furniture", "customer": "Divya", "price": 3000, "quantity": 1, "month": "Jan"}
]


def revenue_by_category(data):
    return {
        category: sum(x["price"] * x["quantity"] for x in data if x["category"] == category)
        for category in {x["category"] for x in data}
    }


def top_customers(data, n):
    customer_sales = defaultdict(float)

    for x in data:
        customer_sales[x["customer"]] += x["price"] * x["quantity"]

    return sorted(customer_sales.items(), key=lambda x: x[1], reverse=True)[:n]


def partition_orders(data):
    high_value = [x for x in data if x["price"] * x["quantity"] >= 3000]
    low_value = [x for x in data if x["price"] * x["quantity"] < 3000]

    return high_value, low_value


def monthwise_sales(data):
    return {
        month: sum(x["price"] * x["quantity"] for x in data if x["month"] == month)
        for month in {x["month"] for x in data}
    }


def repeat_customers(data):
    customer_count = Counter(x["customer"] for x in data)

    return {
        customer: count
        for customer, count in customer_count.items()
        if count > 1
    }


def average_basket(data):
    basket_values = [
        x["price"] * x["quantity"]
        for x in data
    ]

    return mean(basket_values)


print("Revenue By Category:", revenue_by_category(sales))
print("Top 3 Customers:", top_customers(sales, 3))

high, low = partition_orders(sales)

print("High Value Orders:", high)
print("Low Value Orders:", low)

print("Monthwise Sales:", monthwise_sales(sales))
print("Repeat Customers:", repeat_customers(sales))
print("Average Basket:", average_basket(sales))


# 2. Multi-level grouping using nested dictionary comprehensions

grouped_sales = defaultdict(lambda: defaultdict(int))

for x in sales:
    grouped_sales[x["region"]][x["city"]] += 1

result = {
    region: dict(cities)
    for region, cities in grouped_sales.items()
}

print("Region City Order Count:", result)


# 3. Handle missing price using custom exception

def validate_sales(data):
    valid_rows = []

    for x in data:
        try:
            if "price" not in x or x["price"] is None:
                raise DataQualityError("Missing price")

            valid_rows.append(x)

        except DataQualityError as e:
            print("Data Error:", e)

    return valid_rows


valid_sales = validate_sales(sales)

print("Valid Sales:", len(valid_sales))


# 4. Compare Python results with SQL-style results

python_revenue = revenue_by_category(valid_sales)

sql_revenue = {}

for category in set(x["category"] for x in valid_sales):
    sql_revenue[category] = sum(
        x["price"] * x["quantity"]
        for x in valid_sales
        if x["category"] == category
    )

print("Python Revenue:", python_revenue)
print("SQL-style Revenue:", sql_revenue)

assert python_revenue == sql_revenue

print("Python and SQL results match!")


# 5. Loop versus comprehension

loop_result = []

for x in valid_sales:
    if x["price"] > 1000:
        loop_result.append(x)

comprehension_result = [
    x for x in valid_sales if x["price"] > 1000
]

print("Loop Result:", loop_result)
print("Comprehension Result:", comprehension_result)

assert loop_result == comprehension_result

print("All test cases passed!")
