import os
import pyodbc
from concurrent.futures import ThreadPoolExecutor

# 1. OrderDAO CRUD with parameterised queries and connection context manager
def connect():
    server = os.getenv("SQL_SERVER", "localhost")
    database = os.getenv("SQL_DATABASE", "Day17DB")
    return pyodbc.connect(
        "DRIVER={ODBC Driver 18 for SQL Server};"
        f"SERVER={server};DATABASE={database};"
        "Trusted_Connection=yes;TrustServerCertificate=yes;",
        timeout=5
    )

class OrderDAO:
    def create(self, customer, product, quantity, amount):
        with connect() as con:
            cur = con.cursor()
            cur.execute(
                "INSERT INTO Orders(customer_name, product_name, quantity, amount, status) "
                "VALUES (?, ?, ?, ?, ?)",
                customer, product, quantity, amount, "NEW"
            )
            cur.execute("SELECT CAST(SCOPE_IDENTITY() AS INT)")
            return cur.fetchone()[0]

    def get_by_id(self, order_id):
        with connect() as con:
            cur = con.cursor()
            cur.execute("SELECT * FROM Orders WHERE order_id = ?", order_id)
            return cur.fetchone()

    def update_status(self, order_id, status):
        with connect() as con:
            cur = con.cursor()
            cur.execute("UPDATE Orders SET status=? WHERE order_id=?", status, order_id)
            return cur.rowcount

    def delete(self, order_id):
        with connect() as con:
            cur = con.cursor()
            cur.execute("DELETE FROM Orders WHERE order_id=?", order_id)
            return cur.rowcount

    def list(self):
        with connect() as con:
            cur = con.cursor()
            cur.execute("SELECT * FROM Orders")
            return cur.fetchall()


# 2. Stored procedure call; rollback on insufficient stock/error
def place_order(customer, product, quantity, amount):
    con = connect()
    try:
        cur = con.cursor()
        cur.execute("{CALL usp_PlaceOrder (?, ?, ?, ?)}",
                    customer, product, quantity, amount)
        result = cur.fetchone()
        con.commit()
        return result
    except Exception:
        con.rollback()
        raise
    finally:
        con.close()


# 3. SQL injection demonstration and parameterised prevention
def unsafe_search(name):
    with connect() as con:
        query = "SELECT * FROM Orders WHERE customer_name = '" + name + "'"
        return con.cursor().execute(query).fetchall()

def safe_search(name):
    with connect() as con:
        return con.cursor().execute(
            "SELECT * FROM Orders WHERE customer_name = ?", name
        ).fetchall()


# 4. View fetch methods
def read_summary():
    with connect() as con:
        cur = con.cursor()
        cur.execute("SELECT * FROM vw_order_summary")
        print("fetchone:", cur.fetchone())
        print("fetchmany:", cur.fetchmany(3))
        print("fetchall:", cur.fetchall())


# 5. Twenty concurrent orders; each task opens its own DB connection
def order_task(n):
    return place_order(f"Customer{n}", "Pen", 1, 100)

def place_twenty_orders():
    with ThreadPoolExecutor(max_workers=5) as pool:
        return list(pool.map(order_task, range(1, 21)))


if __name__ == "__main__":
    dao = OrderDAO()
    try:
        order_id = dao.create("Asha", "Pen", 2, 50)
        print("Created:", order_id)
        print("Get:", dao.get_by_id(order_id))
        print("Update:", dao.update_status(order_id, "PAID"))
        print("List:", dao.list())
        print("Unsafe demo:", unsafe_search("' OR 1=1 --"))
        print("Safe query:", safe_search("' OR 1=1 --"))
        read_summary()
        # Uncomment after SQL setup:
        # print(place_order("Ravi", "Laptop", 999, 50000))  # should rollback
        # print(place_twenty_orders())
    except pyodbc.Error as e:
        print("Database error:", e)
