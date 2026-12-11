from exception import RiderNotFoundError
from dao.interfaces import IRiderService
from dao.database_context import create_database_context
from util import DBConnection
from dao.support_services import validate
from dao.support_services import DispatchService


class RiderService(IRiderService):
    connection = None

    def __init__(self, db=None):
        if db is None:
            RiderService.connection = DBConnection.get_connection()
            db = create_database_context()
        self.db = db

    def get_rider_by_id(self, rider_id):
        rows = self.db.all('Rider', RiderID=rider_id)
        if not rows:
            raise RiderNotFoundError(f'Rider {rider_id} not found')
        return rows[0]

    def get_all_riders(self):
        return self.db.all('Rider')

    def add_rider(self, rider_data):
        validate(rider_data)
        return self.db.insert('Rider', rider_data)

    def update_rider(self, rider_data):
        validate(rider_data)
        self.get_rider_by_id(rider_data['RiderID'])
        data = {k: v for k, v in rider_data.items() if k != 'RiderID'}
        return self.db.update('Rider', 'RiderID', rider_data['RiderID'], data)

    def delete_rider(self, rider_id):
        self.get_rider_by_id(rider_id)
        return self.db.delete('Rider', 'RiderID', rider_id)

    def accept_order(self, rider_id, order_id):
        DispatchService(self.db).assign_rider(order_id, rider_id)

    def complete_delivery(self, order_id):
        DispatchService(self.db).complete_delivery(order_id)
