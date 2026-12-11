from entity.person import prop
from entity.person import Person


class Customer(Person):
    customer_id, address, order_history = prop("customer_id"), prop("address"), prop("order_history")
    def __init__(self, customer_id=0, first_name="", last_name="", phone="NA", address=""):
        super().__init__(first_name, last_name, phone)
        self.customer_id, self.address, self.order_history = customer_id, address, []
    def place_order(self, order): self.order_history.append(order)
    def describe(self): return f"Customer {self.get_full_name()} at {self.address}"
