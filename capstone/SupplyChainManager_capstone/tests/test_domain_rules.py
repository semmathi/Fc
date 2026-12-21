import unittest
from decimal import Decimal
from dao.domain_rules import positive_decimal, next_status, validate_allocation, matching_slab
from exception.app_exceptions import ValidationError, InvalidScanSequenceError, AllocationError, FreightSlabNotFoundError

class DomainRuleTests(unittest.TestCase):
    def test_positive_decimal_valid_integer(self): self.assertEqual(positive_decimal(3), Decimal('3.00'))
    def test_positive_decimal_valid_string(self): self.assertEqual(positive_decimal('2.45'), Decimal('2.45'))
    def test_positive_decimal_rejects_zero(self):
        with self.assertRaises(ValidationError): positive_decimal('0')
    def test_positive_decimal_rejects_negative(self):
        with self.assertRaises(ValidationError): positive_decimal('-1')
    def test_positive_decimal_rejects_text(self):
        with self.assertRaises(ValidationError): positive_decimal('abc')
    def test_created_departure_sets_in_transit(self): self.assertEqual(next_status('CREATED','DEPARTED',1,1,2),'IN_TRANSIT')
    def test_created_cannot_arrive(self):
        with self.assertRaises(InvalidScanSequenceError): next_status('CREATED','ARRIVED',1,1,2)
    def test_first_departure_must_be_origin(self):
        with self.assertRaises(InvalidScanSequenceError): next_status('CREATED','DEPARTED',2,1,2)
    def test_arrival_keeps_in_transit(self): self.assertEqual(next_status('IN_TRANSIT','ARRIVED',3,1,2,'DEPARTED',1),'IN_TRANSIT')
    def test_out_for_delivery_at_destination(self): self.assertEqual(next_status('IN_TRANSIT','OUT_FOR_DELIVERY',2,1,2,'ARRIVED',2),'OUT_FOR_DELIVERY')
    def test_out_for_delivery_wrong_hub_rejected(self):
        with self.assertRaises(InvalidScanSequenceError): next_status('IN_TRANSIT','OUT_FOR_DELIVERY',3,1,2,'ARRIVED',3)
    def test_departure_requires_arrival_at_same_hub(self):
        with self.assertRaises(InvalidScanSequenceError): next_status('IN_TRANSIT','DEPARTED',3,1,2,'DEPARTED',1)
    def test_out_for_delivery_requires_destination_arrival(self):
        with self.assertRaises(InvalidScanSequenceError): next_status('IN_TRANSIT','OUT_FOR_DELIVERY',2,1,2,'DEPARTED',1)
    def test_delivered_after_out_for_delivery(self): self.assertEqual(next_status('OUT_FOR_DELIVERY','DELIVERED',2,1,2),'DELIVERED')
    def test_delivered_wrong_hub_rejected(self):
        with self.assertRaises(InvalidScanSequenceError): next_status('OUT_FOR_DELIVERY','DELIVERED',1,1,2)
    def test_delivered_cannot_be_modified(self):
        with self.assertRaises(InvalidScanSequenceError): next_status('DELIVERED','ARRIVED',2,1,2)
    def test_allocation_within_order_weight(self): self.assertEqual(validate_allocation('5.00','1.00','2.50'),Decimal('3.50'))
    def test_allocation_cannot_exceed_order_weight(self):
        with self.assertRaises(AllocationError): validate_allocation('5','4','2')
    def test_weight_slab_match(self): self.assertEqual(matching_slab('5',[(0,5,75),(5,10,125)]),Decimal('125.00'))
    def test_allocation_rejects_zero(self):
        with self.assertRaises(ValidationError): validate_allocation('5','0','0')
    def test_invalid_scan_event_rejected(self):
        with self.assertRaises(ValidationError): next_status('CREATED','UNKNOWN',1,1,2)
    def test_weight_slab_upper_bound_is_exclusive(self):
        self.assertEqual(matching_slab('5',[(0,5,75),(5,10,125)]),Decimal('125.00'))
    def test_weight_slab_gap_rejected(self):
        with self.assertRaises(FreightSlabNotFoundError): matching_slab('11',[(0,5,75),(5,10,125)])

if __name__=='__main__': unittest.main()
