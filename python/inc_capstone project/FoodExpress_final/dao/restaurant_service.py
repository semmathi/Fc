from dao.interfaces import IRestaurantService
from dao.database_context import create_database_context
from util import DBConnection
from dao.support_services import validate
from exception import RestaurantAtCapacityError, RestaurantNotFoundError


class RestaurantService(IRestaurantService):
    connection = None

    def __init__(self, db=None):
        if db is None:
            RestaurantService.connection = DBConnection.get_connection()
            db = create_database_context()
        self.db = db

    def get_restaurant_by_id(self, restaurant_id):
        rows = self.db.all('Restaurant', RestaurantID=restaurant_id)
        if not rows:
            raise RestaurantNotFoundError(f'Restaurant {restaurant_id} not found')
        return rows[0]

    def get_all_restaurants(self):
        return self.db.all('Restaurant')

    def add_restaurant(self, restaurant_data):
        validate(restaurant_data)
        return self.db.insert('Restaurant', restaurant_data)

    def update_restaurant(self, restaurant_data):
        validate(restaurant_data)
        self.get_restaurant_by_id(restaurant_data['RestaurantID'])
        data = {k: v for k, v in restaurant_data.items() if k != 'RestaurantID'}
        return self.db.update('Restaurant', 'RestaurantID', restaurant_data['RestaurantID'], data)

    def delete_restaurant(self, restaurant_id):
        self.get_restaurant_by_id(restaurant_id)
        return self.db.delete('Restaurant', 'RestaurantID', restaurant_id)

    def is_at_capacity(self, restaurant_id):
        r = self.get_restaurant_by_id(restaurant_id)
        return self.db.queue_size(restaurant_id) >= r['CapacityPerHour']

    def accept_order(self, restaurant_id):
        if self.is_at_capacity(restaurant_id):
            raise RestaurantAtCapacityError(f'Restaurant {restaurant_id} is at capacity')
        return True
