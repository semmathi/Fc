"""Mock-based tests for MongoDB activity logging; no MongoDB server required."""
import unittest
from datetime import datetime, timezone
from unittest.mock import MagicMock, patch

from dao.activity_logger import ActivityLogger


class ActivityLoggerMockTests(unittest.TestCase):
    def setUp(self):
        self.logger = ActivityLogger()
        self.database = MagicMock(name="mongo_database")
        self.collection = MagicMock(name="activity_log_collection")
        self.database.__getitem__.return_value = self.collection
        self.database.__getitem__.side_effect = lambda name: self.collection

    @patch("dao.activity_logger.MongoConnection.get_database")
    def test_log_inserts_audit_document(self, get_database):
        get_database.return_value = self.database

        self.logger.log("CREATE_SHIPMENT", 88, "dispatcher", {"carrier_id": 7})

        document = self.collection.insert_one.call_args.args[0]
        self.assertEqual(document["operation_name"], "CREATE_SHIPMENT")
        self.assertEqual(document["related_record_id"], "88")
        self.assertEqual(document["actor"], "dispatcher")
        self.assertEqual(document["details"], {"carrier_id": 7})
        self.assertIsInstance(document["occurred_at"], datetime)
        self.assertEqual(document["occurred_at"].tzinfo, timezone.utc)

    @patch("dao.activity_logger.MongoConnection.get_database")
    def test_log_uses_system_actor_when_actor_is_missing(self, get_database):
        get_database.return_value = self.database

        self.logger.log("AUTO_OPEN_DELAY_EXCEPTION", 501, None)

        document = self.collection.insert_one.call_args.args[0]
        self.assertEqual(document["actor"], "SYSTEM")
        self.assertEqual(document["details"], {})

    @patch("dao.activity_logger.MongoConnection.get_database")
    def test_find_filters_by_record_and_date_range(self, get_database):
        get_database.return_value = self.database
        self.collection.find.return_value.sort.return_value = [{"related_record_id": "88"}]
        start = datetime(2026, 1, 1, tzinfo=timezone.utc)
        end = datetime(2026, 1, 31, tzinfo=timezone.utc)

        results = self.logger.find(record_id=88, start=start, end=end)

        self.collection.find.assert_called_once_with({
            "related_record_id": "88",
            "occurred_at": {"$gte": start, "$lte": end},
        })
        self.collection.find.return_value.sort.assert_called_once_with("occurred_at", 1)
        self.assertEqual(results, [{"related_record_id": "88"}])

    @patch("dao.activity_logger.MongoConnection.get_database")
    def test_counts_by_operation_uses_aggregation_pipeline(self, get_database):
        get_database.return_value = self.database
        expected = [{"_id": "CREATE_SHIPMENT", "count": 3}]
        self.collection.aggregate.return_value = expected

        result = self.logger.counts_by_operation()

        pipeline = self.collection.aggregate.call_args.args[0]
        self.assertEqual(pipeline[0]["$group"]["_id"], "$operation_name")
        self.assertEqual(pipeline[1], {"$sort": {"_id": 1}})
        self.assertEqual(result, expected)

    @patch("dao.activity_logger.MongoConnection.get_database", side_effect=RuntimeError("Mongo unavailable"))
    def test_mongo_failure_does_not_raise_from_log(self, get_database):
        # SQL business work must not be undone by an audit-log outage.
        with patch("builtins.print") as print_mock:
            self.logger.log("CREATE_SHIPMENT", 88, "dispatcher")
        print_mock.assert_called_once()


if __name__ == "__main__":
    unittest.main()
