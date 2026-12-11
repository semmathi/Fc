"""All SQL lives here."""
from contextlib import contextmanager
from exception import DataAccessError
from util import DBConnection, ROOT
from dao.interfaces import IDatabaseContext

class DatabaseContext(IDatabaseContext):
    def run(self, sql, params=()):
        try:
            cur = DBConnection.get_connection().cursor(dictionary=True)
            try:
                cur.execute(sql, params)
                return cur.fetchall() if cur.with_rows else cur.lastrowid or cur.rowcount
            finally:
                cur.close()
        except Exception as e:
            raise DataAccessError(f"Database error: {e}") from e

    @contextmanager
    def transaction(self):
        # DBConnection returns a thread-local pooled connection, so a transaction
        # stays on one connection while independent worker threads can run in parallel.
        con = DBConnection.get_connection()
        con.start_transaction()
        try:
            yield
            con.commit()
        except Exception:
            con.rollback()
            raise

    # table and column names come from fixed code, values are always parameters
    def all(self, table, **where):
        clause = " AND ".join(f"{k}=%s" for k in where)
        return self.run(f"SELECT * FROM `{table}`" + (f" WHERE {clause}" if where else ""), tuple(where.values()))

    def insert(self, table, data):
        cols, marks = ",".join(data), ",".join(["%s"] * len(data))
        return self.run(f"INSERT INTO `{table}`({cols}) VALUES({marks})", tuple(data.values()))

    def update(self, table, key, key_value, data):
        sets = ",".join(f"{k}=%s" for k in data)
        return self.run(f"UPDATE `{table}` SET {sets} WHERE {key}=%s", (*data.values(), key_value))

    def delete(self, table, key, key_value):
        return self.run(f"DELETE FROM `{table}` WHERE {key}=%s", (key_value,))

    def delivered_summary(self, restaurant_id, start, end):
        return self.run(
            "SELECT COUNT(*) AS order_count, COALESCE(SUM(TotalAmount),0) AS gross_amount "
            "FROM `Order` WHERE RestaurantID=%s AND Status='Delivered' "
            "AND DATE(OrderDate) BETWEEN %s AND %s", (restaurant_id, start, end))[0]

    def payout_history(self, restaurant_id=None, week_start=None):
        filters = {"RestaurantID": restaurant_id, "WeekStart": week_start}
        used = {k: v for k, v in filters.items() if v is not None}
        where = " WHERE " + " AND ".join(f"{k}=%s" for k in used) if used else ""
        return self.run(f"SELECT * FROM RestaurantPayout{where} ORDER BY WeekStart DESC, RestaurantID", tuple(used.values()))

    def queue_size(self, restaurant_id):
        return self.run("SELECT COUNT(*) n FROM `Order` WHERE RestaurantID=%s AND Status IN ('Placed','Assigned') "
                        "AND OrderDate>=NOW()-INTERVAL 1 HOUR", (restaurant_id,))[0]["n"]

    def initialise(self):
        con = DBConnection.get_connection(use_database=False)
        try:
            cur = con.cursor()
            try:
                for statement in (ROOT / "sql" / "schema.sql").read_text().split(";"):
                    if statement.strip():
                        cur.execute(statement)
            finally:
                cur.close()
        finally:
            con.close()


def create_database_context() -> IDatabaseContext:
    """Services depend on the interface; only this function names the concrete class."""
    return DatabaseContext()
