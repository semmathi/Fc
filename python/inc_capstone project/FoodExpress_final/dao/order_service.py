from dao.interfaces import IOrderService
from dao.database_context import create_database_context
from util import DBConnection
from dao.support_services import validate
from dao.support_services import PaymentService, DispatchService
from entity import MenuItem, OrderItem, Order, Restaurant
from exception import EmptyOrderError, InvalidMenuItemError, OrderNotFoundError, PaymentDeclinedError, RestaurantAtCapacityError


class OrderService(IOrderService):
    connection = None

    def __init__(self, db=None, payment=None):
        if db is None:
            OrderService.connection = DBConnection.get_connection()
            db = create_database_context()
        self.db = db
        self.payment = payment or PaymentService()

    def get_order_by_id(self, order_id):
        rows = self.db.all('Order', OrderID=order_id)
        if not rows:
            raise OrderNotFoundError(f'Order {order_id} not found')
        return rows[0]

    def get_all_orders(self):
        return self.db.all('Order')

    def add_order(self, order_data):
        return self.place_order(order_data['CustomerID'], order_data['RestaurantID'], order_data['Items'], order_data.get('Payment', 'card'))

    def update_order(self, order_data):
        validate(order_data)
        self.get_order_by_id(order_data['OrderID'])
        data = {k: v for k, v in order_data.items() if k != 'OrderID'}
        return self.db.update('Order', 'OrderID', order_data['OrderID'], data)

    def delete_order(self, order_id):
        self.get_order_by_id(order_id)
        return self.db.delete('Order', 'OrderID', order_id)

    def calculate_total(self, order_id):
        self.get_order_by_id(order_id)
        prices = {m['ItemID']: m['Price'] for m in self.db.all('MenuItem')}
        return sum(prices[i['ItemID']] * i['Quantity'] for i in self.db.all('OrderItem', OrderID=order_id))

    def assign_rider(self, order_id, rider_id):
        DispatchService(self.db).assign_rider(order_id, rider_id)

    def mark_delivered(self, order_id):
        DispatchService(self.db).complete_delivery(order_id)

    def place_order(self, customer_id, restaurant_id, cart, method="card"):
        """cart = {item_id: quantity}. Returns (order_id, status, total)."""
        if not cart: raise EmptyOrderError("An order needs at least one item")
        with self.db.transaction():
            menu = {m["ItemID"]: m for m in self.db.all("MenuItem", RestaurantID=restaurant_id)}
            items = []
            for item_id, qty in cart.items():
                if item_id not in menu:
                    raise InvalidMenuItemError(f"Item {item_id} is not on restaurant {restaurant_id}'s menu")
                m = menu[item_id]
                items.append(OrderItem(menu_item=MenuItem(item_id, m["ItemName"], m["Price"]), quantity=qty))
            total = Order(items=items).calculate_total()
            r = self.db.all("Restaurant", RestaurantID=restaurant_id)[0]
            status = "Placed"
            try:
                Restaurant(restaurant_id, r["Name"], r["CapacityPerHour"], self.db.queue_size(restaurant_id)).accept_order()
                self.payment.charge(total, method)
            except RestaurantAtCapacityError:
                status = "Queued"  # not charged yet
            except PaymentDeclinedError:
                status = "PendingPayment"
            order_id = self.db.insert("Order", {"CustomerID": customer_id, "RestaurantID": restaurant_id,
                                                "Status": status, "TotalAmount": total})
            for item in items:
                self.db.insert("OrderItem", {"OrderID": order_id, "ItemID": item.menu_item.item_id, "Quantity": item.quantity})
        return order_id, status, total
