from entity.person import prop
from entity.person import Person
from exception import RiderUnavailableError


class Rider(Person):
    rider_id, vehicle_type = prop("rider_id"), prop("vehicle_type")
    status, current_order = prop("status"), prop("current_order")
    def __init__(self, rider_id=0, first_name="", last_name="", vehicle_type="Bike", status="Offline", phone="NA"):
        super().__init__(first_name, last_name, phone)
        self.rider_id, self.vehicle_type, self.status, self.current_order = rider_id, vehicle_type, status, None
    def accept_order(self, order):
        if self.status.upper() != "AVAILABLE":
            raise RiderUnavailableError(f"Rider {self.rider_id} is {self.status}")
        self.status, self.current_order = "BUSY", order
    def complete_delivery(self): self.status, self.current_order = "AVAILABLE", None
    def describe(self): return f"Rider {self.get_full_name()} on {self.vehicle_type} ({self.status})"
