from decimal import Decimal, InvalidOperation
from exception.app_exceptions import ValidationError, InvalidScanSequenceError, AllocationError, FreightSlabNotFoundError

ALLOWED_STATUSES = {'CREATED', 'IN_TRANSIT', 'OUT_FOR_DELIVERY', 'DELIVERED'}
SCAN_TRANSITIONS = {
    'CREATED': {'DEPARTED'},
    'IN_TRANSIT': {'ARRIVED', 'DEPARTED', 'OUT_FOR_DELIVERY'},
    'OUT_FOR_DELIVERY': {'DELIVERED'},
    'DELIVERED': set(),
}

def positive_decimal(value, label='Weight'):
    try: amount = Decimal(str(value))
    except (InvalidOperation, ValueError): raise ValidationError(f'{label} must be a valid number.')
    if not amount.is_finite() or amount <= 0: raise ValidationError(f'{label} must be greater than zero.')
    return amount.quantize(Decimal('0.01'))

def next_status(current_status, event_type, hub_id=None, origin_hub_id=None, destination_hub_id=None,
                previous_event=None, previous_hub_id=None):
    event = str(event_type).strip().upper()
    if event not in {'ARRIVED', 'DEPARTED', 'OUT_FOR_DELIVERY', 'DELIVERED'}:
        raise ValidationError('Unsupported scan event type.')
    if event not in SCAN_TRANSITIONS.get(current_status, set()):
        raise InvalidScanSequenceError(f'{event} is not valid when shipment status is {current_status}.')
    if current_status == 'CREATED' and event == 'DEPARTED' and hub_id != origin_hub_id:
        raise InvalidScanSequenceError('The first departure must be from the origin hub.')
    if current_status == 'IN_TRANSIT':
        if event == 'ARRIVED' and previous_event == 'ARRIVED':
            raise InvalidScanSequenceError('A shipment must depart from the previous hub before another arrival.')
        if event == 'DEPARTED' and (previous_event != 'ARRIVED' or previous_hub_id != hub_id):
            raise InvalidScanSequenceError('A shipment can depart a hub only after arriving at that same hub.')
        if event == 'OUT_FOR_DELIVERY' and (hub_id != destination_hub_id or previous_event != 'ARRIVED' or previous_hub_id != destination_hub_id):
            raise InvalidScanSequenceError('Out-for-delivery requires an arrival scan at the destination hub.')
    if event == 'DELIVERED' and hub_id != destination_hub_id:
        raise InvalidScanSequenceError('Delivery must be recorded at the destination hub.')
    if event == 'ARRIVED': return 'IN_TRANSIT'
    return {'DEPARTED':'IN_TRANSIT','OUT_FOR_DELIVERY':'OUT_FOR_DELIVERY','DELIVERED':'DELIVERED'}[event]

def validate_allocation(order_weight, already_allocated, new_allocation):
    total = Decimal(str(already_allocated)) + positive_decimal(new_allocation, 'Allocated weight')
    if total > Decimal(str(order_weight)):
        raise AllocationError('Total allocations cannot exceed the original order weight.')
    return total

def matching_slab(total_weight, slabs):
    total = Decimal(str(total_weight))
    for minimum, maximum, rate in slabs:
        if Decimal(str(minimum)) <= total < Decimal(str(maximum)):
            return Decimal(str(rate)).quantize(Decimal('0.01'))
    raise FreightSlabNotFoundError(f'No freight slab matches shipment weight {total} kg.')
