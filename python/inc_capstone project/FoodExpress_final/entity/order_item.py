from entity.person import prop


class OrderItem:
    order_item_id, menu_item = prop("order_item_id"), prop("menu_item")
    quantity = prop("quantity", lambda v: v > 0, "Quantity must be greater than zero")
    def __init__(self, order_item_id=0, menu_item=None, quantity=1):
        self.order_item_id, self.menu_item, self.quantity = order_item_id, menu_item, quantity
    def subtotal(self): return self.menu_item.price * self.quantity
