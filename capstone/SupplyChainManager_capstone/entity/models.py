from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Optional

@dataclass
class Contact:
    id: int; phone: str; alt_phone: Optional[str] = None; email: Optional[str] = None
@dataclass
class User:
    id: int; username: str; full_name: str; role: str; customer_id: Optional[int] = None
@dataclass
class Customer:
    id: int; user_id: int; contact_id: int
@dataclass
class Address:
    id: int; street: str; city: str; state: str; pincode: str; customer_id: int
@dataclass
class Carrier:
    id: int; name: str; contact_id: int; is_fragile_certified: bool
@dataclass
class Hub:
    id: int; name: str; city: str; contact_id: int
@dataclass
class WeightSlab:
    id: int; min_weight: Decimal; max_weight: Decimal; rate: Decimal
@dataclass
class Shipment:
    id: int; created_at: datetime; eta: datetime; status: str; freight_charge: Decimal; carrier_id: int; origin_hub_id: int; destination_hub_id: int
@dataclass
class CustomerOrder:
    id: int; order_date: datetime; weight_kg: Decimal; is_fragile: bool; customer_id: int; address_id: int
@dataclass
class ShipmentOrder:
    order_id: int; shipment_id: int; allocated_weight_kg: Decimal; assigned_at: datetime
@dataclass
class Scan:
    id: int; shipment_id: int; hub_id: int; event_type: str; scan_time: datetime; scanned_by: int
@dataclass
class ExceptionCase:
    id: int; shipment_id: int; exception_type: str; reason: str; status: str; opened_at: datetime; resolved_at: Optional[datetime] = None; resolution_note: Optional[str] = None; resolved_by: Optional[int] = None
