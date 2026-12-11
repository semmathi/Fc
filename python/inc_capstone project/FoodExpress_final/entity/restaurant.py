from dataclasses import dataclass
from entity.person import prop
from exception import RestaurantAtCapacityError


@dataclass(frozen=True)
class Location:
    lat: float = 0.0
    lon: float = 0.0
    def distance_to(self, other):
        return ((self.lat - other.lat) ** 2 + (self.lon - other.lon) ** 2) ** 0.5 * 111


class Restaurant:
    restaurant_id, name, menu = prop("restaurant_id"), prop("name"), prop("menu")
    capacity_per_hour, current_queue_size = prop("capacity_per_hour"), prop("current_queue_size")
    def __init__(self, restaurant_id=0, name="", capacity_per_hour=10, current_queue_size=0):
        self.restaurant_id, self.name, self.menu = restaurant_id, name, []
        if capacity_per_hour <= 0:
            raise ValueError("CapacityPerHour must be greater than zero")
        if current_queue_size < 0 or current_queue_size > capacity_per_hour:
            raise ValueError("CurrentQueueSize must be between zero and CapacityPerHour")
        self.capacity_per_hour, self.current_queue_size = capacity_per_hour, current_queue_size
    def is_at_capacity(self): return self.current_queue_size >= self.capacity_per_hour
    def accept_order(self, order=None):
        if self.is_at_capacity():
            raise RestaurantAtCapacityError(f"{self.name} is at capacity")
        self.current_queue_size += 1
