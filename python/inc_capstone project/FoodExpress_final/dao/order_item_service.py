from dao.interfaces import IOrderItemService
from dao.database_context import create_database_context
from util import DBConnection
from dao.support_services import validate
from exception import InvalidMenuItemError, OrderNotFoundError, OrderItemNotFoundError


class OrderItemService(IOrderItemService):
    connection = None

    def __init__(self, db=None):
        if db is None:
            OrderItemService.connection = DBConnection.get_connection()
            db = create_database_context()
        self.db = db

    def get_order_item_by_id(self, order_item_id):
        rows = self.db.all('OrderItem', OrderItemID=order_item_id)
        if not rows:
            raise OrderItemNotFoundError(f'OrderItem {order_item_id} not found')
        return rows[0]

    def get_all_order_items(self):
        return self.db.all('OrderItem')

    def add_order_item(self, order_item_data):
        with self.db.transaction():
            self._check_item(order_item_data)
            validate(order_item_data)
            new_id = self.db.insert('OrderItem', order_item_data)
            self._recalculate(order_item_data['OrderID'])
        return new_id

    def update_order_item(self, order_item_data):
        with self.db.transaction():
            old = self.get_order_item_by_id(order_item_data['OrderItemID'])
            self._check_item(order_item_data)
            validate(order_item_data)
            data = {k: v for k, v in order_item_data.items() if k != 'OrderItemID'}
            self.db.update('OrderItem', 'OrderItemID', order_item_data['OrderItemID'], data)
            for order_id in {old['OrderID'], order_item_data['OrderID']}:
                self._recalculate(order_id)

    def delete_order_item(self, order_item_id):
        with self.db.transaction():
            order_id = self.get_order_item_by_id(order_item_id)['OrderID']
            self.db.delete('OrderItem', 'OrderItemID', order_item_id)
            self._recalculate(order_id)

    def subtotal(self, order_item_id):
        i = self.get_order_item_by_id(order_item_id)
        return self.db.all('MenuItem', ItemID=i['ItemID'])[0]['Price'] * i['Quantity']

    def _recalculate(self, order_id):
        prices = {m["ItemID"]: m["Price"] for m in self.db.all("MenuItem")}
        total = sum(prices[i["ItemID"]] * i["Quantity"] for i in self.db.all("OrderItem", OrderID=order_id))
        self.db.update("Order", "OrderID", order_id, {"TotalAmount": total})

    def _check_item(self, data):
        order = self.db.all("Order", OrderID=data["OrderID"])
        if not order: raise OrderNotFoundError(f"Order {data['OrderID']} not found")
        if not self.db.all("MenuItem", ItemID=data["ItemID"], RestaurantID=order[0]["RestaurantID"]):
            raise InvalidMenuItemError("Item does not belong to the order's restaurant")
