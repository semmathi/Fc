from abc import ABC, abstractmethod
from datetime import datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from hashlib import pbkdf2_hmac
from secrets import token_hex
import hmac
from exception.app_exceptions import *
from util.db_connection import DBConnection
from dao.activity_logger import ActivityLogger
from dao.domain_rules import positive_decimal, next_status, validate_allocation

class SupplyChainService(ABC):
    @abstractmethod
    def login(self, username, password): ...
    @abstractmethod
    def register_customer(self, name, phone, username, password, alt_phone=None, email=None): ...
    @abstractmethod
    def add_address(self, customer_id, street, city, state, pincode): ...
    @abstractmethod
    def place_order(self, customer_id, address_id, weight_kg, is_fragile): ...
    @abstractmethod
    def create_shipment(self, carrier_id, origin_hub_id, destination_hub_id, eta, actor): ...
    @abstractmethod
    def link_order(self, shipment_id, order_id, allocated_weight_kg, actor): ...
    @abstractmethod
    def record_scan(self, shipment_id, hub_id, event_type, user_id, actor): ...
    @abstractmethod
    def calculate_freight(self, shipment_id, actor): ...
    @abstractmethod
    def open_exception(self, shipment_id, exception_type, reason, actor): ...
    @abstractmethod
    def resolve_exception(self, exception_id, note, user_id, actor): ...
    @abstractmethod
    def find_delayed_shipments(self): ...
    @abstractmethod
    def auto_open_overdue_exceptions(self, actor='SYSTEM'): ...
    @abstractmethod
    def customer_orders(self, customer_id): ...
    @abstractmethod
    def scan_history(self, shipment_id, customer_view=False): ...
    @abstractmethod
    def report_on_time_by_carrier(self): ...
    @abstractmethod
    def report_avg_transit_by_route(self): ...
    @abstractmethod
    def report_exceptions_by_type(self): ...

class SupplyChainServiceImpl(SupplyChainService):
    connection = None
    def __init__(self, connection=None, logger=None):
        if connection is not None:
            self.connection = connection
        else:
            if type(self).connection is None:
                type(self).connection = DBConnection.get_connection()
            self.connection = type(self).connection
        self.logger=logger or ActivityLogger()
    def _one(self, sql, params=()):
        cur=self.connection.cursor(); cur.execute(sql, params); row=cur.fetchone(); cur.close(); return row
    def _all(self, sql, params=()):
        cur=self.connection.cursor(); cur.execute(sql, params); rows=cur.fetchall(); cur.close(); return rows
    def _write(self, sql, params=()):
        cur=self.connection.cursor(); cur.execute(sql, params); value=getattr(cur,'lastrowid',None); cur.close(); return value
    @staticmethod
    def _required(value, label):
        if value is None or not str(value).strip(): raise ValidationError(f'{label} is required.')
        return str(value).strip()
    @staticmethod
    def _positive_decimal(value, label='Weight'):
        return positive_decimal(value, label)
    @staticmethod
    def _hash_password(password, salt=None):
        salt=salt or token_hex(16)
        digest=pbkdf2_hmac('sha256',password.encode(),bytes.fromhex(salt),200000).hex()
        return f'{salt}${digest}'
    @staticmethod
    def _verify_password(password, stored):
        try:
            salt,digest=stored.split('$',1)
            return hmac.compare_digest(SupplyChainServiceImpl._hash_password(password,salt).split('$',1)[1],digest)
        except Exception: return False
    def login(self, username, password):
        row=self._one("SELECT u.id,u.username,u.password,u.full_name,u.role,c.id FROM [user] u LEFT JOIN customer c ON c.user_id=u.id WHERE u.username=? AND u.is_active=1",(self._required(username,'Username'),))
        if not row or not self._verify_password(password,row[2]): raise AuthenticationError('Invalid username/password or inactive account.')
        if row[4]=='CUSTOMER' and row[5] is None: raise AuthenticationError('Customer login is not linked to a customer profile.')
        return {'id':row[0],'username':row[1],'full_name':row[3],'role':row[4],'customer_id':row[5]}
    def register_customer(self,name,phone,username,password,alt_phone=None,email=None):
        name=self._required(name,'Name'); phone=self._required(phone,'Phone'); username=self._required(username,'Username')
        if len(password)<8: raise ValidationError('Password must contain at least 8 characters.')
        try:
            cur=self.connection.cursor(); cur.execute('INSERT INTO contact(phone,alt_phone,email) VALUES(?,?,?)',(phone,alt_phone,email)); contact_id=cur.execute('SELECT CAST(SCOPE_IDENTITY() AS INT)').fetchone()[0]
            cur.execute("INSERT INTO [user](username,password,full_name,role,is_active) VALUES(?,?,?,'CUSTOMER',1)",(username,self._hash_password(password),name)); user_id=cur.execute('SELECT CAST(SCOPE_IDENTITY() AS INT)').fetchone()[0]
            cur.execute('INSERT INTO customer(user_id,contact_id) VALUES(?,?)',(user_id,contact_id)); customer_id=cur.execute('SELECT CAST(SCOPE_IDENTITY() AS INT)').fetchone()[0]
            self.connection.commit(); cur.close()
        except Exception as exc:
            self.connection.rollback(); raise DuplicateRecordError(f'Customer registration failed (phone or username may already exist): {exc}')
        self.logger.log('REGISTER_CUSTOMER',customer_id,username,{'customer_name':name}); return customer_id
    def add_address(self,customer_id,street,city,state,pincode):
        vals=[self._required(v,k) for v,k in [(street,'Street'),(city,'City'),(state,'State'),(pincode,'Pincode')]]
        if not self._one('SELECT id FROM customer WHERE id=?',(customer_id,)): raise RecordNotFoundError('Customer not found.')
        try:
            cur=self.connection.cursor(); cur.execute('INSERT INTO address(street,city,state,pincode,customer_id) VALUES(?,?,?,?,?)',(*vals,customer_id)); row=cur.execute('SELECT CAST(SCOPE_IDENTITY() AS INT)').fetchone(); self.connection.commit(); cur.close()
        except Exception: self.connection.rollback(); raise
        self.logger.log('ADD_ADDRESS',row[0],str(customer_id),{'city':city}); return row[0]
    def place_order(self,customer_id,address_id,weight_kg,is_fragile):
        weight=self._positive_decimal(weight_kg)
        if not isinstance(is_fragile,bool): raise ValidationError('Fragile must be True or False.')
        if not self._one('SELECT id FROM address WHERE id=? AND customer_id=?',(address_id,customer_id)): raise AuthorizationError('Choose one of your own delivery addresses.')
        try:
            cur=self.connection.cursor(); cur.execute('INSERT INTO customer_order(weight_kg,is_fragile,address_id) VALUES(?,?,?)',(weight,int(is_fragile),address_id)); oid=cur.execute('SELECT CAST(SCOPE_IDENTITY() AS INT)').fetchone()[0]; self.connection.commit(); cur.close()
        except Exception: self.connection.rollback(); raise
        self.logger.log('PLACE_ORDER',oid,str(customer_id),{'weight_kg':str(weight),'is_fragile':is_fragile}); return oid
    def create_shipment(self,carrier_id,origin_hub_id,destination_hub_id,eta,actor):
        if origin_hub_id==destination_hub_id: raise ValidationError('Origin and destination hubs must differ.')
        if isinstance(eta,str):
            try: eta=datetime.fromisoformat(eta)
            except ValueError: raise ValidationError('ETA must be ISO format: YYYY-MM-DD HH:MM.')
        now=datetime.now()
        if eta < now: raise ValidationError('ETA cannot be before shipment creation time.')
        if not self._one('SELECT id FROM carrier WHERE id=?',(carrier_id,)): raise RecordNotFoundError('Carrier not found.')
        for hid in (origin_hub_id,destination_hub_id):
            if not self._one('SELECT id FROM hub WHERE id=?',(hid,)): raise RecordNotFoundError(f'Hub {hid} not found.')
        try:
            cur=self.connection.cursor(); cur.execute("INSERT INTO shipment(created_at,eta,status,freight_charge,carrier_id,origin_hub_id,destination_hub_id) VALUES(?,?,'CREATED',0,?,?,?)",(now,eta,carrier_id,origin_hub_id,destination_hub_id)); sid=cur.execute('SELECT CAST(SCOPE_IDENTITY() AS INT)').fetchone()[0]; self.connection.commit(); cur.close()
        except Exception: self.connection.rollback(); raise
        self.logger.log('CREATE_SHIPMENT',sid,actor,{'carrier_id':carrier_id,'eta':eta.isoformat()}); return sid
    def link_order(self,shipment_id,order_id,allocated_weight_kg,actor):
        amount=self._positive_decimal(allocated_weight_kg,'Allocated weight')
        try:
            cur=self.connection.cursor()
            # Lock the shipment and order rows so concurrent allocations cannot oversubscribe an order.
            cur.execute('SELECT status,carrier_id FROM shipment WITH (UPDLOCK,HOLDLOCK) WHERE id=?',(shipment_id,)); shipment=cur.fetchone()
            if not shipment: raise RecordNotFoundError('Shipment not found.')
            if shipment[0]=='DELIVERED': raise DeliveredShipmentError('Delivered shipment cannot be modified.')
            cur.execute('SELECT weight_kg,is_fragile FROM customer_order WITH (UPDLOCK,HOLDLOCK) WHERE id=?',(order_id,)); order=cur.fetchone()
            if not order: raise RecordNotFoundError('Order not found.')
            cur.execute('SELECT is_fragile_certified FROM carrier WHERE id=?',(shipment[1],)); carrier=cur.fetchone()
            if order[1] and not carrier[0]: raise FragileCarrierError('Fragile order requires a fragile-certified carrier.')
            cur.execute('SELECT COALESCE(SUM(allocated_weight_kg),0) FROM shipment_order WHERE order_id=?',(order_id,)); already=cur.fetchone()[0]
            validate_allocation(order[0], already, amount)
            cur.execute('SELECT allocated_weight_kg FROM shipment_order WHERE order_id=? AND shipment_id=?',(order_id,shipment_id)); existing=cur.fetchone()
            if existing:
                cur.execute('UPDATE shipment_order SET allocated_weight_kg=? WHERE order_id=? AND shipment_id=?',(Decimal(str(existing[0]))+amount,order_id,shipment_id))
            else:
                cur.execute('INSERT INTO shipment_order(order_id,shipment_id,allocated_weight_kg) VALUES(?,?,?)',(order_id,shipment_id,amount))
            cur.execute('UPDATE shipment SET freight_charge=0 WHERE id=?',(shipment_id,)); self.connection.commit(); cur.close()
        except Exception:
            self.connection.rollback()
            raise
        self.logger.log('LINK_ORDER',shipment_id,actor,{'order_id':order_id,'allocated_weight_kg':str(amount)})
    def record_scan(self,shipment_id,hub_id,event_type,user_id,actor):
        event=self._required(event_type,'Event type').upper()
        allowed={'DEPARTED','ARRIVED','OUT_FOR_DELIVERY','DELIVERED'}
        if event not in allowed: raise ValidationError(f'Event must be one of {sorted(allowed)}.')
        row=self._one('SELECT status,origin_hub_id,destination_hub_id,eta FROM shipment WITH (UPDLOCK,HOLDLOCK) WHERE id=?',(shipment_id,))
        if not row: raise RecordNotFoundError('Shipment not found.')
        status,origin,destination,eta=row
        if status=='DELIVERED': raise DeliveredShipmentError('Delivered shipment cannot be modified.')
        previous=self._one('SELECT TOP 1 event_type,hub_id FROM scan WHERE shipment_id=? ORDER BY scan_time DESC,id DESC',(shipment_id,))
        previous_event,previous_hub=(previous[0],previous[1]) if previous else (None,None)
        new_status=next_status(status,event,hub_id,origin,destination,previous_event,previous_hub)
        if not self._one('SELECT id FROM hub WHERE id=?',(hub_id,)): raise RecordNotFoundError('Hub not found.')
        try:
            cur=self.connection.cursor(); cur.execute('INSERT INTO scan(shipment_id,hub_id,event_type,scan_time,scanned_by) VALUES(?,?,?,?,?)',(shipment_id,hub_id,event,datetime.now(),user_id)); cur.execute('UPDATE shipment SET status=? WHERE id=?',(new_status,shipment_id)); self.connection.commit(); cur.close()
        except Exception: self.connection.rollback(); raise
        self.logger.log('RECORD_SCAN',shipment_id,actor,{'event_type':event,'hub_id':hub_id,'status':new_status})
        return new_status
    def calculate_freight(self,shipment_id,actor):
        sh=self._one('SELECT status FROM shipment WHERE id=?',(shipment_id,))
        if not sh: raise RecordNotFoundError('Shipment not found.')
        if sh[0]=='DELIVERED': raise DeliveredShipmentError('Delivered shipment cannot be modified.')
        row=self._one('SELECT COALESCE(SUM(allocated_weight_kg),0) FROM shipment_order WHERE shipment_id=?',(shipment_id,))
        total=Decimal(str(row[0]))
        if total<=0: raise ValidationError('Link at least one order allocation before calculating freight.')
        slab=self._one('SELECT TOP 1 rate FROM weight_slab WHERE ? >= min_weight AND ? < max_weight ORDER BY min_weight DESC',(total,total))
        if not slab: raise FreightSlabNotFoundError(f'No freight slab matches shipment weight {total} kg.')
        charge=Decimal(str(slab[0])).quantize(Decimal('0.01'))
        try:
            cur=self.connection.cursor(); cur.execute('UPDATE shipment SET freight_charge=? WHERE id=?',(charge,shipment_id)); self.connection.commit(); cur.close()
        except Exception: self.connection.rollback(); raise
        self.logger.log('CALCULATE_FREIGHT',shipment_id,actor,{'total_allocated_weight_kg':str(total),'charge':str(charge)}); return total,charge
    def find_delayed_shipments(self):
        now=datetime.now()
        return self._all("SELECT id,eta,status,carrier_id FROM shipment WHERE eta < ? AND status <> 'DELIVERED' ORDER BY eta",(now,))
    def auto_open_overdue_exceptions(self, actor='SYSTEM'):
        now=datetime.now(); rows=self._all("SELECT id,eta FROM shipment WHERE eta < ? AND status <> 'DELIVERED' AND NOT EXISTS (SELECT 1 FROM exception_case e WHERE e.shipment_id=shipment.id AND e.exception_type='DELAY')",(now-timedelta(hours=24),))
        created=[]
        for sid,eta in rows:
            try:
                cur=self.connection.cursor(); cur.execute("INSERT INTO exception_case(shipment_id,exception_type,reason,status,opened_at) VALUES(?,'DELAY',?,'OPEN',?)",(sid,'Shipment is more than 24 hours past ETA.',now)); eid=cur.execute('SELECT CAST(SCOPE_IDENTITY() AS INT)').fetchone()[0]; self.connection.commit(); cur.close(); created.append(eid); self.logger.log('AUTO_OPEN_DELAY_EXCEPTION',eid,actor,{'shipment_id':sid})
            except Exception: self.connection.rollback(); raise
        return created
    def open_exception(self,shipment_id,exception_type,reason,actor):
        shipment=self._one('SELECT eta,status FROM shipment WHERE id=?',(shipment_id,))
        if not shipment: raise RecordNotFoundError('Shipment not found.')
        if shipment[1]=='DELIVERED' or shipment[0] >= datetime.now(): raise BusinessRuleViolation('An exception can only be opened for a shipment that is already past its ETA and not delivered.')
        reason=self._required(reason,'Reason'); kind=self._required(exception_type,'Exception type').upper()
        try:
            cur=self.connection.cursor(); cur.execute("INSERT INTO exception_case(shipment_id,exception_type,reason,status,opened_at) VALUES(?,?,?,'OPEN',?)",(shipment_id,kind,reason,datetime.now())); eid=cur.execute('SELECT CAST(SCOPE_IDENTITY() AS INT)').fetchone()[0]; self.connection.commit(); cur.close()
        except Exception: self.connection.rollback(); raise
        self.logger.log('OPEN_EXCEPTION',eid,actor,{'shipment_id':shipment_id,'type':kind}); return eid
    def resolve_exception(self,exception_id,note,user_id,actor):
        note=self._required(note,'Resolution note')
        row=self._one("SELECT status FROM exception_case WHERE id=?",(exception_id,))
        if not row: raise RecordNotFoundError('Exception case not found.')
        if row[0]=='RESOLVED': raise AlreadyResolvedError('This exception case is already resolved.')
        try:
            cur=self.connection.cursor(); cur.execute("UPDATE exception_case SET status='RESOLVED',resolved_at=?,resolution_note=?,resolved_by=? WHERE id=? AND status='OPEN'",(datetime.now(),note,user_id,exception_id));
            if cur.rowcount != 1: raise AlreadyResolvedError('This exception case was resolved by another user.')
            self.connection.commit(); cur.close()
        except Exception: self.connection.rollback(); raise
        self.logger.log('RESOLVE_EXCEPTION',exception_id,actor,{'resolution_note':note})
    def list_addresses(self,customer_id): return self._all('SELECT id,street,city,state,pincode FROM address WHERE customer_id=? ORDER BY id',(customer_id,))
    def list_unassigned_orders(self):
        return self._all("SELECT o.id,o.weight_kg,o.is_fragile,a.customer_id FROM customer_order o JOIN address a ON a.id=o.address_id WHERE NOT EXISTS(SELECT 1 FROM shipment_order so WHERE so.order_id=o.id GROUP BY so.order_id HAVING SUM(so.allocated_weight_kg)>=o.weight_kg) ORDER BY o.id")
    def customer_orders(self,customer_id):
        return self._all("SELECT o.id,o.weight_kg,o.is_fragile,COALESCE(s.status,'NOT_YET_SHIPPED'),s.eta,s.id FROM customer_order o JOIN address a ON a.id=o.address_id LEFT JOIN shipment_order so ON so.order_id=o.id LEFT JOIN shipment s ON s.id=so.shipment_id WHERE a.customer_id=? ORDER BY o.id,s.id",(customer_id,))
    def scan_history(self,shipment_id,customer_view=False):
        cols='sc.scan_time,sc.event_type,h.name' if customer_view else 'sc.scan_time,sc.event_type,h.name,u.full_name'
        return self._all(f'SELECT {cols} FROM scan sc JOIN hub h ON h.id=sc.hub_id JOIN [user] u ON u.id=sc.scanned_by WHERE sc.shipment_id=? ORDER BY sc.scan_time,sc.id',(shipment_id,))
    def customer_scan_history(self, customer_id, order_id):
        rows=self._all('SELECT sc.scan_time,sc.event_type,h.name,so.shipment_id FROM customer_order o JOIN address a ON a.id=o.address_id JOIN shipment_order so ON so.order_id=o.id JOIN scan sc ON sc.shipment_id=so.shipment_id JOIN hub h ON h.id=sc.hub_id WHERE o.id=? AND a.customer_id=? ORDER BY sc.scan_time,sc.id',(order_id,customer_id))
        if not rows and not self._one('SELECT o.id FROM customer_order o JOIN address a ON a.id=o.address_id WHERE o.id=? AND a.customer_id=?',(order_id,customer_id)):
            raise RecordNotFoundError('That order does not belong to your account.')
        if not rows: raise RecordNotFoundError('No shipment scan history is available for this order yet.')
        return rows
    def list_carriers(self): return self._all('SELECT id,name,is_fragile_certified FROM carrier ORDER BY name')
    def list_hubs(self): return self._all('SELECT id,name,city FROM hub ORDER BY name')
    def list_shipments(self): return self._all('SELECT id,status,eta,freight_charge,carrier_id FROM shipment ORDER BY id DESC')
    def list_exceptions(self): return self._all('SELECT id,shipment_id,exception_type,reason,status,opened_at FROM exception_case ORDER BY opened_at DESC')
    def report_on_time_by_carrier(self):
        return self._all('SELECT carrier_name,total_shipments,on_time_shipments,on_time_percentage FROM vw_carrier_on_time_delivery ORDER BY carrier_name')
    def report_avg_transit_by_route(self):
        return self._all("SELECT oh.name+' -> '+dh.name route,AVG(CAST(DATEDIFF(MINUTE,s.created_at,d.scan_time) AS DECIMAL(12,2)))/60.0 avg_transit_hours,COUNT(s.id) delivered_shipments FROM shipment s JOIN hub oh ON oh.id=s.origin_hub_id JOIN hub dh ON dh.id=s.destination_hub_id JOIN scan d ON d.shipment_id=s.id AND d.event_type='DELIVERED' GROUP BY oh.name,dh.name ORDER BY route")
    def report_exceptions_by_type(self):
        return self._all("SELECT exception_type,COUNT(*) total_cases,SUM(CASE WHEN status='OPEN' THEN 1 ELSE 0 END) open_cases,SUM(CASE WHEN status='RESOLVED' THEN 1 ELSE 0 END) resolved_cases FROM exception_case GROUP BY exception_type ORDER BY exception_type")
