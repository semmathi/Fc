from exception import CustomerNotFoundError
from dao.interfaces import ICustomerService
from dao.database_context import create_database_context
from util import DBConnection
from dao.support_services import validate
from dao.order_service import OrderService


class CustomerService(ICustomerService):
    connection = None

    def __init__(self, db=None):
        if db is None:
            CustomerService.connection = DBConnection.get_connection()
            db = create_database_context()
        self.db = db

    def get_customer_by_id(self, customer_id):
        rows = self.db.all('Customer', CustomerID=customer_id)
        if not rows:
            raise CustomerNotFoundError(f'Customer {customer_id} not found')
        return rows[0]

    def get_all_customers(self):
        return self.db.all('Customer')

    def add_customer(self, customer_data):
        validate(customer_data)
        return self.db.insert('Customer', customer_data)

    def update_customer(self, customer_data):
        validate(customer_data)
        self.get_customer_by_id(customer_data['CustomerID'])
        data = {k: v for k, v in customer_data.items() if k != 'CustomerID'}
        return self.db.update('Customer', 'CustomerID', customer_data['CustomerID'], data)

    def delete_customer(self, customer_id):
        self.get_customer_by_id(customer_id)
        return self.db.delete('Customer', 'CustomerID', customer_id)

    def place_order(self, customer_id, restaurant_id, cart):
        return OrderService(self.db).place_order(customer_id, restaurant_id, cart)
