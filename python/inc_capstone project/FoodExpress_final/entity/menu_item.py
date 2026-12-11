from entity.person import prop


class MenuItem:
    item_id, item_name = prop("item_id"), prop("item_name")
    price = prop("price", lambda v: v >= 0, "Price must be non-negative")
    def __init__(self, item_id=0, item_name="", price=0):
        self.item_id, self.item_name, self.price = item_id, item_name, price
    def update_price(self, new_price): self.price = new_price
