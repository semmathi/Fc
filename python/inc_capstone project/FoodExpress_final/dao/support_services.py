from datetime import datetime, timedelta
from entity import Location, Order, Rider
from exception import *

class PaymentService:
    def charge(self, amount, method="card"):
        if method == "fail" or amount > 5000:
            raise PaymentDeclinedError(f"Payment of {amount} declined")

def distance(rider, restaurant):
    return Location(rider["Lat"], rider["Lon"]).distance_to(Location(restaurant["Lat"], restaurant["Lon"]))

class DispatchService:
    def __init__(self, db): self.db = db

    def assign_rider(self, order_id, rider_id):
        with self.db.transaction():
            orders = self.db.all("Order", OrderID=order_id)
            if not orders: raise OrderNotFoundError(f"Order {order_id} not found")
            waiting = orders[0]["Status"] == "Escalated" and not orders[0].get("RiderID")
            if orders[0]["Status"] != "Placed" and not waiting:
                raise ValueError("Only a Placed order, or an Escalated order without a rider, can be assigned")
            r = self.db.all("Rider", RiderID=rider_id)
            if not r: raise RiderUnavailableError(f"Rider {rider_id} not found")
            rider = Rider(rider_id, status=r[0]["Status"])
            rider.accept_order({"OrderID": order_id})
            self.db.update("Rider", "RiderID", rider_id, {"Status": rider.status})
            self.db.update("Order", "OrderID", order_id, {"RiderID": rider_id, "Status": "Assigned"})

    def auto_assign(self, order_id, ranked_rider_ids):
        for rider_id in ranked_rider_ids:
            try:
                self.assign_rider(order_id, rider_id)
                return rider_id
            except RiderUnavailableError:
                continue  # try the next nearest
        raise RiderUnavailableError("No rider available")

    def complete_delivery(self, order_id):
        with self.db.transaction():
            orders = self.db.all("Order", OrderID=order_id)
            if not orders: raise OrderNotFoundError(f"Order {order_id} not found")
            if orders[0]["Status"] not in ("Assigned", "Escalated"): raise ValueError("Order is not out for delivery")
            if not orders[0].get("RiderID"): raise ValueError("Assign a rider before completing the delivery")
            self.db.update("Order", "OrderID", order_id, {"Status": "Delivered", "DeliveredAt": datetime.now()})
            self.db.update("Rider", "RiderID", orders[0]["RiderID"], {"Status": "Available", "AvailableSince": datetime.now()})

class DeliveryMonitorService:
    def check_timeouts(self, orders, max_minutes=45):
        limit = datetime.now() - timedelta(minutes=max_minutes)
        late = [o["OrderID"] for o in orders if o["Status"] in ("Placed", "Assigned") and o["OrderDate"] < limit]
        if late:
            raise DeliveryTimeoutError(f"Orders require dispatcher intervention: {late}", late)
        return None

    def escalate_timeouts(self, db, max_minutes=45):
        """Raise DeliveryTimeoutError for overdue orders, catch it and mark them Escalated."""
        try:
            self.check_timeouts(db.all("Order"), max_minutes)
        except DeliveryTimeoutError as error:
            with db.transaction():
                for order_id in error.order_ids:
                    db.update("Order", "OrderID", order_id, {"Status": "Escalated"})
            return error.order_ids
        return []


def validate(data):
    if "Phone" in data and not str(data["Phone"]).strip(): raise ValueError("Phone must not be blank")
    if "Price" in data and float(data["Price"]) < 0: raise ValueError("Price must be non-negative")
    if "Quantity" in data and int(data["Quantity"]) <= 0: raise ValueError("Quantity must be greater than zero")
