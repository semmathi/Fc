import os
import time
import threading
from queue import Queue
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor
import pyodbc

# 1. Race condition and Lock
balance = 0
lock = threading.Lock()

def unsafe_add(amount):
    global balance
    old = balance
    time.sleep(0.0001)
    balance = old + amount

def safe_add(amount):
    global balance
    with lock:
        balance += amount

def race_demo():
    global balance
    balance = 0
    with ThreadPoolExecutor(max_workers=10) as pool:
        list(pool.map(unsafe_add, [1] * 500))
    print("Without lock:", balance)
    balance = 0
    with ThreadPoolExecutor(max_workers=10) as pool:
        list(pool.map(safe_add, [1] * 500))
    print("With lock:", balance)


# 2. I/O-bound vs CPU-bound experiment (GIL)
def io_task(n):
    time.sleep(0.2)
    return n

def cpu_task(n):
    return sum(i * i for i in range(200000))

def timing_demo():
    jobs = range(8)
    start = time.perf_counter()
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(io_task, jobs))
    print("I/O threads:", round(time.perf_counter() - start, 3), "seconds")

    start = time.perf_counter()
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(cpu_task, jobs))
    print("CPU threads:", round(time.perf_counter() - start, 3), "seconds")

    start = time.perf_counter()
    with ProcessPoolExecutor(max_workers=4) as pool:
        list(pool.map(cpu_task, jobs))
    print("CPU processes:", round(time.perf_counter() - start, 3), "seconds")


# Database connection helper
def connect():
    server = os.getenv("SQL_SERVER", "localhost")
    database = os.getenv("SQL_DATABASE", "Day17DB")
    return pyodbc.connect(
        "DRIVER={ODBC Driver 18 for SQL Server};"
        f"SERVER={server};DATABASE={database};"
        "Trusted_Connection=yes;TrustServerCertificate=yes;",
        timeout=5
    )


# 3. Transaction: debit, credit, commit or rollback
class TransferService:
    def transfer(self, source, target, amount):
        con = connect()
        try:
            cur = con.cursor()
            cur.execute(
                "UPDATE BankAccounts SET balance=balance-? "
                "WHERE account_id=? AND balance>=?", amount, source, amount
            )
            if cur.rowcount != 1:
                raise ValueError("Insufficient balance or source account missing")
            cur.execute(
                "UPDATE BankAccounts SET balance=balance+? WHERE account_id=?",
                amount, target
            )
            if cur.rowcount != 1:
                raise ValueError("Target account not found")
            con.commit()
            return "Transfer successful"
        except Exception:
            con.rollback()
            raise
        finally:
            con.close()


# 4. Stored procedure with OUTPUT status
def transfer_procedure(source, target, amount):
    con = connect()
    try:
        cur = con.cursor()
        status = cur.execute("""
            DECLARE @result INT;
            EXEC dbo.usp_Transfer ?, ?, ?, @result OUTPUT;
            SELECT @result;
        """, source, target, amount).fetchval()
        con.commit()
        if status != 0:
            raise RuntimeError(f"Transfer failed, status={status}")
        return "Stored procedure transfer successful"
    except Exception:
        con.rollback()
        raise
    finally:
        con.close()


# 5. Producer and worker using queue.Queue
def worker(q):
    service = TransferService()
    while True:
        item = q.get()
        try:
            if item is None:
                break
            try:
                print(service.transfer(*item))
            except Exception as e:
                print("Transfer error:", e)
        finally:
            q.task_done()

def queue_demo():
    q = Queue()
    thread = threading.Thread(target=worker, args=(q,))
    thread.start()
    q.put((1, 2, 100))
    q.put((2, 1, 50))
    q.join()
    q.put(None)
    q.join()
    thread.join()


if __name__ == "__main__":
    race_demo()
    timing_demo()
    # Uncomment after running bank_transfer_setup.sql:
    # print(TransferService().transfer(1, 2, 100))
    # print(transfer_procedure(1, 2, 50))
    # queue_demo()
