import unittest
from datetime import datetime, timedelta
from unittest.mock import MagicMock
from dao.customer_service import CustomerService
from dao.restaurant_service import RestaurantService
from dao.menu_item_service import MenuItemService
from dao.rider_service import RiderService
from dao.order_service import OrderService
from dao.order_item_service import OrderItemService
from dao.support_services import PaymentService, DispatchService, DeliveryMonitorService, distance
from exception import *
from dao.report_generator import ReportGenerator
from dao.payout_service import PayoutService
from entity import *

def fake_db(queue=0):
    db = MagicMock()
    rows = {"MenuItem": [{"ItemID": 1, "ItemName": "Dosa", "Price": 100}],
            "Restaurant": [{"Name": "R", "CapacityPerHour": 5}]}
    db.all.side_effect = lambda table, **where: rows.get(table, [])
    db.queue_size.return_value = queue
    db.insert.return_value = 7
    return db

class FoodExpressTests(unittest.TestCase):
    def test_empty_order(self):
        with self.assertRaisesRegex(EmptyOrderError, "at least one item"): OrderService(fake_db()).place_order(1, 1, {})
    def test_capacity(self):
        with self.assertRaises(RestaurantAtCapacityError): Restaurant(1, "R", 5, 5).accept_order()
    def test_below_capacity(self):
        r = Restaurant(1, "R", 5, 4); r.accept_order(); self.assertTrue(r.is_at_capacity())
    def test_queued_at_capacity(self):
        self.assertEqual(OrderService(fake_db(5)).place_order(1, 1, {1: 1})[1], "Queued")
    def test_busy_rider(self):
        with self.assertRaises(RiderUnavailableError): Order(1, items=[OrderItem(menu_item=MenuItem(price=1))]).assign_rider(Rider(status="Busy"))
    def test_available_rider(self):
        o = Order(1, items=[OrderItem(menu_item=MenuItem(price=1))]); o.assign_rider(Rider(status="Available")); self.assertEqual(o.status, "Assigned")
    def test_wrong_menu_item(self):
        with self.assertRaises(InvalidMenuItemError): OrderService(fake_db()).place_order(1, 1, {99: 1})
    def test_payment_declined(self):
        with self.assertRaises(PaymentDeclinedError): PaymentService().charge(10, "fail")
    def test_payment_ok(self):
        self.assertIsNone(PaymentService().charge(10))
    def test_pending_payment(self):
        self.assertEqual(OrderService(fake_db()).place_order(1, 1, {1: 1}, "fail")[1], "PendingPayment")
    def test_timeout(self):
        old = {"OrderID": 1, "Status": "Placed", "OrderDate": datetime.now() - timedelta(hours=2)}
        with self.assertRaises(DeliveryTimeoutError): DeliveryMonitorService().check_timeouts([old])
    def test_no_timeout(self):
        self.assertIsNone(DeliveryMonitorService().check_timeouts([]))
    def test_order_not_found(self):
        with self.assertRaisesRegex(OrderNotFoundError, "Order 5 not found"): OrderService(fake_db()).get_order_by_id(5)
    def test_order_found(self):
        db = MagicMock(); db.all.return_value = [{"OrderID": 5}]
        self.assertEqual(OrderService(db).get_order_by_id(5)["OrderID"], 5)
    def test_order_saved_once(self):
        db = fake_db()
        self.assertEqual(OrderService(db).place_order(1, 1, {1: 2}), (7, "Placed", 200))
        self.assertEqual([c.args[0] for c in db.insert.call_args_list].count("Order"), 1)
    def test_quantity_boundaries(self):
        for q in (0, -1):
            with self.subTest(q=q), self.assertRaises(ValueError): OrderItem(quantity=q)
    def test_negative_price(self):
        with self.assertRaises(ValueError): MenuItem().update_price(-1)
    def test_blank_phone(self):
        with self.assertRaises(ValueError): Customer(phone=" ")
    def test_empty_reports(self):
        r = ReportGenerator()
        self.assertEqual((r.get_idle_riders([]), r.get_frequent_customers([], 1)), ([], {}))
    def test_idle_and_frequent(self):
        r = ReportGenerator()
        rider = {"Status": "Available", "AvailableSince": datetime.now() - timedelta(hours=1)}
        self.assertEqual(r.get_idle_riders([rider]), [rider])
        self.assertEqual(r.get_frequent_customers([{"CustomerID": 1}] * 2, 1), {1: 2})
    def test_sales_revenue_average(self):
        r = ReportGenerator()
        order = {"RestaurantID": 1, "Status": "Placed", "TotalAmount": 50}
        self.assertEqual(r.get_top_selling_items([{"ItemID": 1, "Quantity": 1}, {"ItemID": 2, "Quantity": 3}], 1), [(2, 3)])
        self.assertEqual(r.get_revenue_by_restaurant([order, order]), {1: 100})
        self.assertEqual(r.get_average_delivery_time_by_restaurant([order]), {})


    def test_order_requires_items_when_none(self):
        with self.assertRaises(EmptyOrderError): Order(1, items=None)

    def test_order_requires_items_when_empty(self):
        with self.assertRaises(EmptyOrderError): Order(1, items=[])

    def test_restaurant_rejects_invalid_initial_queue(self):
        with self.assertRaises(ValueError): Restaurant(1, "R", 5, 6)

    def test_restaurant_rejects_zero_capacity(self):
        with self.assertRaises(ValueError): Restaurant(1, "R", 0, 0)

    def test_report_handles_missing_delivery_timestamps(self):
        rows = [{"Status": "Delivered", "DeliveredAt": None, "OrderDate": None, "RestaurantID": 1}]
        self.assertEqual(ReportGenerator().get_average_delivery_time_by_restaurant(rows), {})

    def test_timeout_escalation_returns_empty_list(self):
        db = MagicMock()
        db.all.return_value = []
        self.assertEqual(DeliveryMonitorService().escalate_timeouts(db), [])


    def test_weekly_payout_calculation(self):
        db = MagicMock()
        db.all.return_value = [{"RestaurantID": 2}]
        db.delivered_summary.return_value = {"order_count": 3, "gross_amount": "450.50"}
        result = PayoutService(db).calculate_weekly_payout(2, "2026-12-07")
        self.assertEqual(result["OrderCount"], 3)
        self.assertEqual(str(result["PayoutAmount"]), "450.50")

    def test_weekly_payout_requires_monday(self):
        with self.assertRaises(ValueError): PayoutService(MagicMock()).calculate_weekly_payout(2, "2026-12-08")

    def test_weekly_payout_generate_is_auditable(self):
        db = MagicMock()
        db.all.return_value = [{"RestaurantID": 2}]
        db.delivered_summary.return_value = {"order_count": 1, "gross_amount": "120.00"}; db.payout_history.return_value = []
        db.insert.return_value = 9
        result = PayoutService(db).generate_weekly_payout(2, "2026-12-07")
        self.assertEqual(result["PayoutID"], 9)
        self.assertEqual(result["Status"], "GENERATED")
        db.insert.assert_called_once()

    def test_weekly_payout_duplicate_rejected(self):
        db = MagicMock()
        db.all.return_value = [{"RestaurantID": 2}]
        db.delivered_summary.return_value = {"order_count": 1, "gross_amount": "120.00"}; db.payout_history.return_value = [{"PayoutID": 3}]
        with self.assertRaises(PayoutAlreadyExistsError): PayoutService(db).generate_weekly_payout(2, "2026-12-07")
    def test_timeout_is_escalated(self):
        db = MagicMock()
        db.all.return_value = [{"OrderID": 4, "Status": "Placed", "OrderDate": datetime.now() - timedelta(hours=2)}]
        self.assertEqual(DeliveryMonitorService().escalate_timeouts(db), [4])
        db.update.assert_called_with("Order", "OrderID", 4, {"Status": "Escalated"})
    def test_escalated_order_without_rider_can_be_assigned(self):
        db = MagicMock()
        db.all.side_effect = lambda table, **w: [{"Status": "Escalated", "RiderID": None}] if table == "Order" else [{"Status": "Available"}]
        DispatchService(db).assign_rider(4, 1)
        db.update.assert_any_call("Order", "OrderID", 4, {"RiderID": 1, "Status": "Assigned"})

if __name__ == "__main__":
    unittest.main()
