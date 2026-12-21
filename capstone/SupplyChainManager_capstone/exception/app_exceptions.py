class SupplyChainError(Exception):
    """Base exception for expected application errors."""

class ValidationError(SupplyChainError): pass
class AuthenticationError(SupplyChainError): pass
class AuthorizationError(SupplyChainError): pass
class RecordNotFoundError(SupplyChainError): pass
class BusinessRuleViolation(SupplyChainError): pass
class InvalidScanSequenceError(BusinessRuleViolation): pass
class FragileCarrierError(BusinessRuleViolation): pass
class DeliveredShipmentError(BusinessRuleViolation): pass
class AllocationError(BusinessRuleViolation): pass
class FreightSlabNotFoundError(BusinessRuleViolation): pass
class DuplicateRecordError(BusinessRuleViolation): pass
class AlreadyResolvedError(BusinessRuleViolation): pass
