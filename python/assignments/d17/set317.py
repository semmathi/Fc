import os
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pymongo import MongoClient
from pymongo.errors import PyMongoError
import pyodbc

# 1. FeedbackRepository using MongoDB
MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017/")
client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=3000)
db = client["Day17Learning"]
feedback = db["feedback"]
activity = db["activity_logs"]

class FeedbackRepository:
    def insert_one(self, learner_id, rating, comment):
        return feedback.insert_one({
            "learner_id": learner_id,
            "rating": rating,
            "comment": comment,
            "created_at": datetime.now(timezone.utc)
        })

    def find(self, learner_id):
        return list(feedback.find(
            {"learner_id": learner_id},
            {"_id": 0, "learner_id": 1, "rating": 1, "comment": 1}
        ))

    def update_one(self, learner_id, comment):
        return feedback.update_one(
            {"learner_id": learner_id}, {"$set": {"comment": comment}}
        )

    def delete_one(self, learner_id):
        return feedback.delete_one({"learner_id": learner_id})


# 2. LearnerDAO in SQL Server and combined service
def sql_connect():
    server = os.getenv("SQL_SERVER", "localhost")
    database = os.getenv("SQL_DATABASE", "Day17DB")
    return pyodbc.connect(
        "DRIVER={ODBC Driver 18 for SQL Server};"
        f"SERVER={server};DATABASE={database};"
        "Trusted_Connection=yes;TrustServerCertificate=yes;",
        timeout=5
    )

class LearnerDAO:
    def get_progress(self, learner_id):
        with sql_connect() as con:
            return con.cursor().execute(
                "SELECT learner_id, learner_name, course_name, progress "
                "FROM vw_learner_progress WHERE learner_id=?",
                learner_id
            ).fetchone()

class LearnerService:
    def __init__(self):
        self.dao = LearnerDAO()
        self.repo = FeedbackRepository()

    def get_details(self, learner_id):
        return {
            "sql_progress": self.dao.get_progress(learner_id),
            "mongo_feedback": self.repo.find(learner_id)
        }


# 3. Unique and TTL indexes
def create_indexes():
    feedback.create_index("learner_id", unique=True)
    activity.create_index("event_id", unique=True)
    activity.create_index("created_at", expireAfterSeconds=30 * 24 * 60 * 60)
    print("Unique and TTL indexes created")


# 4. Load feedback for 50 learners concurrently
def load_one(learner_id):
    return FeedbackRepository().find(learner_id)

def concurrent_load():
    ids = range(1, 51)
    start = time.perf_counter()
    with ThreadPoolExecutor(max_workers=10) as pool:
        result = list(pool.map(load_one, ids))
    print("Loaded feedback documents:", sum(len(x) for x in result))
    print("Time:", round(time.perf_counter() - start, 3), "seconds")


# 5. Retry connection failures and raise a clear exception
class ServiceConnectionError(Exception):
    pass

def connect_with_retry(attempts=3):
    for attempt in range(attempts):
        try:
            client.admin.command("ping")
            return True
        except PyMongoError as error:
            if attempt == attempts - 1:
                raise ServiceConnectionError(
                    "Could not connect to MongoDB after retries"
                ) from error
            time.sleep(1)


if __name__ == "__main__":
    try:
        connect_with_retry()
        create_indexes()
        repo = FeedbackRepository()
        repo.insert_one(1, 5, "Good course")
        print("Feedback:", repo.find(1))
        repo.update_one(1, "Very useful course")
        print("Updated:", repo.find(1))
        # Uncomment after running learner_sql_setup.sql:
        # print(LearnerService().get_details(1))
        concurrent_load()
        # repo.delete_one(1)
    except (ServiceConnectionError, PyMongoError, pyodbc.Error) as e:
        print("Service error:", e)
    finally:
        client.close()
