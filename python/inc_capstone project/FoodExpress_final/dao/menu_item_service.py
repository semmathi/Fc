from exception import MenuItemNotFoundError
from dao.interfaces import IMenuItemService
from dao.database_context import create_database_context
from util import DBConnection
from dao.support_services import validate


class MenuItemService(IMenuItemService):
    connection = None

    def __init__(self, db=None):
        if db is None:
            MenuItemService.connection = DBConnection.get_connection()
            db = create_database_context()
        self.db = db

    def get_menu_item_by_id(self, menu_item_id):
        rows = self.db.all('MenuItem', ItemID=menu_item_id)
        if not rows:
            raise MenuItemNotFoundError(f'MenuItem {menu_item_id} not found')
        return rows[0]

    def get_all_menu_items(self):
        return self.db.all('MenuItem')

    def add_menu_item(self, menu_item_data):
        validate(menu_item_data)
        return self.db.insert('MenuItem', menu_item_data)

    def update_menu_item(self, menu_item_data):
        validate(menu_item_data)
        self.get_menu_item_by_id(menu_item_data['ItemID'])
        data = {k: v for k, v in menu_item_data.items() if k != 'ItemID'}
        return self.db.update('MenuItem', 'ItemID', menu_item_data['ItemID'], data)

    def delete_menu_item(self, menu_item_id):
        self.get_menu_item_by_id(menu_item_id)
        return self.db.delete('MenuItem', 'ItemID', menu_item_id)

    def update_price(self, menu_item_id, new_price):
        validate({'Price': new_price})
        self.get_menu_item_by_id(menu_item_id)
        return self.db.update('MenuItem', 'ItemID', menu_item_id, {'Price': new_price})
