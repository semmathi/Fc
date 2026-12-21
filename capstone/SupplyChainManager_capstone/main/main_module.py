from datetime import datetime
from decimal import Decimal
from dao.supply_chain_service import SupplyChainServiceImpl
from dao.activity_logger import ActivityLogger
from util.db_connection import DBConnection
from util.mongo_connection import MongoConnection
from exception.app_exceptions import SupplyChainError

class MainModule:
    def __init__(self): self.service=None; self.user=None
    @staticmethod
    def ask_int(prompt):
        try: return int(input(prompt).strip())
        except ValueError: raise ValueError('Enter a valid whole number.')
    def show_rows(self, rows, headers):
        if not rows: print('No records found.'); return
        print(' | '.join(headers)); print('-'*90)
        for row in rows: print(' | '.join(str(x) if x is not None else '-' for x in row))
    def login(self):
        username=input('Username: ').strip(); password=input('Password: ')
        self.user=self.service.login(username,password); print(f"Welcome, {self.user['full_name']} ({self.user['role']})")
    def customer_menu(self):
        cid=self.user['customer_id']
        while True:
            print('\nCUSTOMER MENU\n1. Add delivery address\n2. View my addresses\n3. Place order\n4. Track my packages\n5. View activity log\n0. Logout')
            ch=input('Choice: ').strip()
            try:
                if ch=='1':
                    aid=self.service.add_address(cid,input('Street: '),input('City: '),input('State: '),input('Pincode: ')); print('Address created:',aid)
                elif ch=='2': self.show_rows(self.service.list_addresses(cid),['ID','Street','City','State','Pincode'])
                elif ch=='3':
                    self.show_rows(self.service.list_addresses(cid),['ID','Street','City','State','Pincode']); aid=self.ask_int('Address ID: '); weight=input('Weight (kg): '); fragile_text=input('Fragile? (y/n): ').strip().lower()
                    if fragile_text not in ('y','n'): raise ValueError('Enter y or n for fragile flag.')
                    fragile=fragile_text=='y'; oid=self.service.place_order(cid,aid,weight,fragile); print('Order created:',oid)
                elif ch=='4':
                    rows=self.service.customer_orders(cid); self.show_rows(rows,['Order','Weight kg','Fragile','Status','ETA','Shipment']);
                    oid=input('Your order ID for scan history (Enter to skip): ').strip()
                    if oid: self.show_rows(self.service.customer_scan_history(cid,int(oid)),['Scan time','Event','Hub','Shipment'])
                elif ch=='5': self.activity_menu()
                elif ch=='0': self.user=None; return
                else: print('Choose a listed option.')
            except (SupplyChainError,ValueError) as exc: print('Unable to complete:',exc)
    def dispatcher_menu(self):
        while True:
            try:
                auto_cases=self.service.auto_open_overdue_exceptions('SYSTEM')
                if auto_cases: print('Automatically opened delay exception case(s):', auto_cases)
            except SupplyChainError as exc: print('Delay monitor warning:', exc)
            print('\nDISPATCHER MENU\n1. Create shipment\n2. List unallocated orders\n3. Allocate order weight to shipment\n4. Calculate freight\n5. Find delayed shipments / auto-open 24h exceptions\n6. Open exception case\n7. Resolve exception case\n8. View shipment scan history\n9. Reports\n10. Activity log\n0. Logout')
            ch=input('Choice: ').strip()
            try:
                if ch=='1':
                    self.show_rows(self.service.list_carriers(),['ID','Carrier','Fragile certified']); self.show_rows(self.service.list_hubs(),['ID','Hub','City'])
                    sid=self.service.create_shipment(self.ask_int('Carrier ID: '),self.ask_int('Origin hub ID: '),self.ask_int('Destination hub ID: '),input('ETA (YYYY-MM-DD HH:MM): '),self.user['username']); print('Shipment created:',sid)
                elif ch=='2': self.show_rows(self.service.list_unassigned_orders(),['Order','Weight kg','Fragile','Customer'])
                elif ch=='3':
                    self.show_rows(self.service.list_shipments(),['Shipment','Status','ETA','Freight','Carrier']); self.show_rows(self.service.list_unassigned_orders(),['Order','Weight kg','Fragile','Customer']); self.service.link_order(self.ask_int('Shipment ID: '),self.ask_int('Order ID: '),input('Allocated weight (kg): '),self.user['username']); print('Order allocation saved.')
                elif ch=='4': total,charge=self.service.calculate_freight(self.ask_int('Shipment ID: '),self.user['username']); print(f'Total allocated weight: {total} kg | Freight: {charge}')
                elif ch=='5': self.show_rows(self.service.find_delayed_shipments(),['Shipment','ETA','Status','Carrier']); ids=self.service.auto_open_overdue_exceptions(self.user['username']); print('Automatically opened >24-hour delay cases:',ids or 'None')
                elif ch=='6': eid=self.service.open_exception(self.ask_int('Shipment ID: '),input('Exception type: '),input('Reason: '),self.user['username']); print('Exception opened:',eid)
                elif ch=='7': self.show_rows(self.service.list_exceptions(),['Case','Shipment','Type','Reason','Status','Opened']); self.service.resolve_exception(self.ask_int('Case ID: '),input('Resolution note: '),self.user['id'],self.user['username']); print('Case resolved.')
                elif ch=='8': self.show_rows(self.service.scan_history(self.ask_int('Shipment ID: ')),['Time','Event','Hub','Scanned by'])
                elif ch=='9': self.reports_menu()
                elif ch=='10': self.activity_menu()
                elif ch=='0': self.user=None; return
                else: print('Choose a listed option.')
            except (SupplyChainError,ValueError) as exc: print('Unable to complete:',exc)
    def hub_menu(self):
        while True:
            print('\nHUB OPERATOR MENU\n1. Record scan\n2. View shipment history\n3. View and resolve exception cases\n0. Logout')
            ch=input('Choice: ').strip()
            try:
                if ch=='1':
                    self.show_rows(self.service.list_shipments(),['Shipment','Status','ETA','Freight','Carrier']); self.show_rows(self.service.list_hubs(),['ID','Hub','City']); status=self.service.record_scan(self.ask_int('Shipment ID: '),self.ask_int('Hub ID: '),input('Event (ARRIVED/DEPARTED/OUT_FOR_DELIVERY/DELIVERED): '),self.user['id'],self.user['username']); print('Shipment status updated:',status)
                elif ch=='2': self.show_rows(self.service.scan_history(self.ask_int('Shipment ID: ')),['Time','Event','Hub','Scanned by'])
                elif ch=='3': self.show_rows(self.service.list_exceptions(),['Case','Shipment','Type','Reason','Status','Opened']); self.service.resolve_exception(self.ask_int('Open case ID: '),input('Resolution note: '),self.user['id'],self.user['username']); print('Case resolved.')
                elif ch=='0': self.user=None; return
                else: print('Choose a listed option.')
            except (SupplyChainError,ValueError) as exc: print('Unable to complete:',exc)
    def reports_menu(self):
        while True:
            print('\nREPORTS\n1. On-time delivery percentage per carrier\n2. Average transit time per route\n3. Exception cases by type\n0. Back')
            ch=input('Choice: ').strip()
            if ch=='1': self.show_rows(self.service.report_on_time_by_carrier(),['Carrier','Shipments','On time','On-time %'])
            elif ch=='2': self.show_rows(self.service.report_avg_transit_by_route(),['Route','Average transit hours','Delivered'])
            elif ch=='3': self.show_rows(self.service.report_exceptions_by_type(),['Type','Total','Open','Resolved'])
            elif ch=='0': return
            else: print('Choose a listed option.')
    def activity_menu(self):
        try:
            logger=ActivityLogger(); record=input('Related record ID (blank for all): ').strip(); start_text=input('Start date/time ISO (optional): ').strip(); end_text=input('End date/time ISO (optional): ').strip(); start=datetime.fromisoformat(start_text) if start_text else None; end=datetime.fromisoformat(end_text) if end_text else None; rows=logger.find(record_id=record or None,start=start,end=end)
            for r in rows: print(r.get('occurred_at'),r.get('operation_name'),r.get('related_record_id'),r.get('actor'),r.get('details'))
            print('Counts by operation:')
            for r in logger.counts_by_operation(): print(r['_id'],r['count'])
        except Exception as exc: print('MongoDB activity log unavailable:',exc)
    def run(self):
        try:
            self.service=SupplyChainServiceImpl()
            while True:
                if self.user is None:
                    print('\nSUPPLY CHAIN SHIPMENT TRACKING AND EXCEPTION MANAGER\n1. Login\n2. Register customer\n0. Exit')
                    ch=input('Choice: ').strip()
                    try:
                        if ch=='1':
                            self.login(); role=self.user['role']
                            if role=='CUSTOMER': self.customer_menu()
                            elif role=='DISPATCHER': self.dispatcher_menu()
                            elif role=='HUB_OPERATOR': self.hub_menu()
                        elif ch=='2':
                            cid=self.service.register_customer(input('Full name: '),input('Phone: '),input('Username: '),input('Password (8+ chars): '),input('Alternate phone (optional): ') or None,input('Email (optional): ') or None); print('Registered. Customer ID:',cid)
                        elif ch=='0': break
                        else: print('Choose a listed option.')
                    except (SupplyChainError,ValueError) as exc: print('Unable to complete:',exc)
        except Exception as exc:
            print('Application could not start or continue:', exc)
        finally:
            DBConnection.close(); MongoConnection.close()

if __name__=='__main__': MainModule().run()
