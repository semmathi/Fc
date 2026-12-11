class EmptyOrderError(Exception): pass
class RestaurantAtCapacityError(Exception): pass
class RiderUnavailableError(Exception): pass
class InvalidMenuItemError(Exception): pass
class OrderNotFoundError(Exception): pass
class PaymentDeclinedError(Exception): pass
class DeliveryTimeoutError(Exception):
    def __init__(self, message="", order_ids=()):
        super().__init__(message)
        self.order_ids = list(order_ids)
class DataAccessError(Exception): pass
class CustomerNotFoundError(Exception): pass
class RestaurantNotFoundError(Exception): pass
class MenuItemNotFoundError(Exception): pass
class RiderNotFoundError(Exception): pass
class OrderItemNotFoundError(Exception): pass
class PayoutAlreadyExistsError(Exception): pass
