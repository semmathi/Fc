from entity.person import prop
from exception import EmptyOrderError


class Order:
    order_id, customer, restaurant = prop("order_id"), prop("customer"), prop("restaurant")
    items, rider, status = prop("items"), prop("rider"), prop("status")
    def __init__(self, order_id=0, customer=None, restaurant=None, items=None, rider=None, status="Placed"):
        if not items:
            raise EmptyOrderError("An order needs at least one item")
        self.order_id, self.customer, self.restaurant = order_id, customer, restaurant
        self.items, self.rider, self.status = items or [], rider, status
    def calculate_total(self): return sum(i.subtotal() for i in self.items)
    def assign_rider(self, rider):
        rider.accept_order(self)
        self.rider, self.status = rider, "Assigned"
    def mark_delivered(self):
        self.status = "Delivered"
        if self.rider: self.rider.complete_delivery()
