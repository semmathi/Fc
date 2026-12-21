"""Mock-based tests for SupplyChainServiceImpl.

These tests exercise service workflows without connecting to SQL Server.
Run from the project root with:
    python -m unittest discover -s unittestmock -v
"""
import unittest
from datetime import datetime, timedelta
from decimal import Decimal
from unittest.mock import MagicMock

from dao.supply_chain_service import SupplyChainServiceImpl
from exception.app_exceptions import (
    AllocationError,
    DeliveredShipmentError,
    FragileCarrierError,
    InvalidScanSequenceError,
    ValidationError,
)


class ServiceMockTests(unittest.TestCase):
    def setUp(self):
        self.connection = MagicMock(name="sql_connection")
        self.logger = MagicMock(name="activity_logger")
        self.service = SupplyChainServiceImpl(self.connection, self.logger)

    def cursor_with_rows(self, rows):
        cursor = MagicMock(name="sql_cursor")
        cursor.execute.return_value = cursor
        cursor.fetchone.side_effect = rows
        self.connection.cursor.return_value = cursor
        return cursor

    def test_customer_registration_commits_and_logs(self):
        cursor = self.cursor_with_rows([(41,), (52,), (63,)])

        customer_id = self.service.register_customer(
            "Asha", "9876543210", "asha01", "StrongPass123", email="asha@example.com"
        )

        self.assertEqual(customer_id, 63)
        self.connection.commit.assert_called_once()
        self.connection.rollback.assert_not_called()
        self.assertEqual(cursor.execute.call_count, 6)
        self.logger.log.assert_called_once_with(
            "REGISTER_CUSTOMER", 63, "asha01", {"customer_name": "Asha"}
        )

    def test_customer_registration_rolls_back_on_database_failure(self):
        cursor = MagicMock(name="sql_cursor")
        cursor.execute.side_effect = RuntimeError("unique constraint")
        self.connection.cursor.return_value = cursor

        with self.assertRaises(Exception):
            self.service.register_customer("Asha", "9876543210", "asha01", "StrongPass123")

        self.connection.rollback.assert_called_once()
        self.connection.commit.assert_not_called()
        self.logger.log.assert_not_called()

    def test_create_shipment_commits_and_logs(self):
        eta = datetime.now() + timedelta(days=2)
        lookup_cursors = [MagicMock(), MagicMock(), MagicMock()]
        for cur in lookup_cursors:
            cur.execute.return_value = cur
        lookup_cursors[0].fetchone.return_value = (7,)  # carrier exists
        lookup_cursors[1].fetchone.return_value = (1,)  # origin exists
        lookup_cursors[2].fetchone.return_value = (2,)  # destination exists
        insert_cursor = MagicMock()
        insert_cursor.execute.return_value = insert_cursor
        insert_cursor.fetchone.return_value = (88,)
        self.connection.cursor.side_effect = lookup_cursors + [insert_cursor]

        shipment_id = self.service.create_shipment(7, 1, 2, eta, "dispatcher")

        self.assertEqual(shipment_id, 88)
        self.connection.commit.assert_called_once()
        self.logger.log.assert_called_once()
        self.assertEqual(self.logger.log.call_args.args[:3], ("CREATE_SHIPMENT", 88, "dispatcher"))

    def test_create_shipment_rejects_same_origin_and_destination(self):
        with self.assertRaises(ValidationError):
            self.service.create_shipment(7, 1, 1, datetime.now() + timedelta(days=1), "dispatcher")
        self.connection.cursor.assert_not_called()

    def test_order_allocation_commits_and_logs(self):
        cursor = self.cursor_with_rows([
            ("CREATED", 7),       # shipment status and carrier
            (Decimal("10.00"), 0),# order weight and fragile flag
            (1,),                  # carrier is fragile certified
            (Decimal("2.00"),),   # existing allocations
            None,                  # no existing shipment/order link
        ])

        result = self.service.link_order(88, 21, "3.00", "dispatcher")

        self.assertIsNone(result)
        self.connection.commit.assert_called_once()
        self.connection.rollback.assert_not_called()
        self.assertTrue(any("INSERT INTO shipment_order" in str(call.args[0]) for call in cursor.execute.call_args_list))
        self.logger.log.assert_called_once_with(
            "LINK_ORDER", 88, "dispatcher", {"order_id": 21, "allocated_weight_kg": "3.00"}
        )

    def test_order_allocation_rejects_over_allocation_and_rolls_back(self):
        self.cursor_with_rows([
            ("CREATED", 7), (Decimal("5.00"), 0), (1,), (Decimal("4.00"),)
        ])

        with self.assertRaises(AllocationError):
            self.service.link_order(88, 21, "2.00", "dispatcher")

        self.connection.rollback.assert_called_once()
        self.connection.commit.assert_not_called()
        self.logger.log.assert_not_called()

    def test_fragile_order_requires_certified_carrier(self):
        self.cursor_with_rows([
            ("CREATED", 7), (Decimal("5.00"), 1), (0,)
        ])

        with self.assertRaises(FragileCarrierError):
            self.service.link_order(88, 21, "1.00", "dispatcher")

        self.connection.rollback.assert_called_once()
        self.connection.commit.assert_not_called()

    def test_delivered_shipment_cannot_receive_allocation(self):
        self.cursor_with_rows([("DELIVERED", 7)])

        with self.assertRaises(DeliveredShipmentError):
            self.service.link_order(88, 21, "1.00", "dispatcher")

        self.connection.rollback.assert_called_once()

    def test_record_scan_updates_status_and_logs(self):
        lookup_cursors = [MagicMock(), MagicMock(), MagicMock()]
        for cur in lookup_cursors:
            cur.execute.return_value = cur
        lookup_cursors[0].fetchone.return_value = ("CREATED", 1, 2, datetime.now() + timedelta(days=1))
        lookup_cursors[1].fetchone.return_value = None  # first scan
        lookup_cursors[2].fetchone.return_value = (1,)  # origin hub exists
        write_cursor = MagicMock()
        write_cursor.execute.return_value = write_cursor
        self.connection.cursor.side_effect = lookup_cursors + [write_cursor]

        status = self.service.record_scan(88, 1, "DEPARTED", 9, "hub_operator")

        self.assertEqual(status, "IN_TRANSIT")
        self.connection.commit.assert_called_once()
        self.assertTrue(any("INSERT INTO scan" in str(call.args[0]) for call in write_cursor.execute.call_args_list))
        self.logger.log.assert_called_once_with(
            "RECORD_SCAN", 88, "hub_operator",
            {"event_type": "DEPARTED", "hub_id": 1, "status": "IN_TRANSIT"}
        )

    def test_record_scan_rolls_back_for_invalid_scan_sequence(self):
        lookup_cursors = [MagicMock(), MagicMock()]
        for cur in lookup_cursors:
            cur.execute.return_value = cur
        lookup_cursors[0].fetchone.return_value = ("CREATED", 1, 2, datetime.now() + timedelta(days=1))
        lookup_cursors[1].fetchone.return_value = None
        self.connection.cursor.side_effect = lookup_cursors

        with self.assertRaises(InvalidScanSequenceError):
            self.service.record_scan(88, 2, "DEPARTED", 9, "hub_operator")

        # Sequence validation occurs before the write transaction begins.
        self.connection.rollback.assert_not_called()
        self.connection.commit.assert_not_called()
        self.logger.log.assert_not_called()

    def test_freight_calculation_updates_shipment_and_logs(self):
        lookup_cursors = [MagicMock(), MagicMock(), MagicMock()]
        for cur in lookup_cursors:
            cur.execute.return_value = cur
        lookup_cursors[0].fetchone.return_value = ("IN_TRANSIT",)
        lookup_cursors[1].fetchone.return_value = (Decimal("6.50"),)
        lookup_cursors[2].fetchone.return_value = (Decimal("125.00"),)
        update_cursor = MagicMock()
        update_cursor.execute.return_value = update_cursor
        self.connection.cursor.side_effect = lookup_cursors + [update_cursor]

        total, charge = self.service.calculate_freight(88, "dispatcher")

        self.assertEqual(total, Decimal("6.50"))
        self.assertEqual(charge, Decimal("125.00"))
        self.connection.commit.assert_called_once()
        self.assertTrue(any("UPDATE shipment SET freight_charge" in str(call.args[0]) for call in update_cursor.execute.call_args_list))
        self.logger.log.assert_called_once_with(
            "CALCULATE_FREIGHT", 88, "dispatcher",
            {"total_allocated_weight_kg": "6.50", "charge": "125.00"}
        )

    def test_freight_calculation_rejects_empty_shipment(self):
        self.cursor_with_rows([("CREATED",), (Decimal("0.00"),)])

        with self.assertRaises(ValidationError):
            self.service.calculate_freight(88, "dispatcher")

        self.connection.commit.assert_not_called()
        self.logger.log.assert_not_called()

    def test_open_exception_commits_and_logs(self):
        lookup_cursor = self.cursor_with_rows([(
            datetime.now() - timedelta(hours=30), "IN_TRANSIT"
        )])
        insert_cursor = MagicMock()
        insert_cursor.execute.return_value = insert_cursor
        insert_cursor.fetchone.return_value = (501,)
        self.connection.cursor.side_effect = [lookup_cursor, insert_cursor]

        exception_id = self.service.open_exception(88, "DELAY", "Shipment overdue", "dispatcher")

        self.assertEqual(exception_id, 501)
        self.connection.commit.assert_called_once()
        self.logger.log.assert_called_once_with(
            "OPEN_EXCEPTION", 501, "dispatcher", {"shipment_id": 88, "type": "DELAY"}
        )

    def test_resolve_exception_commits_and_logs(self):
        lookup_cursor = self.cursor_with_rows([("OPEN",)])
        update_cursor = MagicMock()
        update_cursor.execute.return_value = update_cursor
        update_cursor.rowcount = 1
        self.connection.cursor.side_effect = [lookup_cursor, update_cursor]

        result = self.service.resolve_exception(501, "Delivered to recipient", 9, "hub_operator")

        self.assertIsNone(result)
        self.connection.commit.assert_called_once()
        self.logger.log.assert_called_once_with(
            "RESOLVE_EXCEPTION", 501, "hub_operator", {"resolution_note": "Delivered to recipient"}
        )


if __name__ == "__main__":
    unittest.main()
