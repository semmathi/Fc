
import pytest
from unittest.mock import MagicMock, patch
from datetime import datetime as DateTime

from booking_service import (
    BookingService,
    BookingError,
    PaymentError,
    DatabaseError
)


@pytest.fixture
def booking_mocks():
    dao = MagicMock()
    payment = MagicMock()

    dao.get_available_seats.return_value = 10
    payment.charge.return_value = True

    service = BookingService(dao, payment)
    return service, dao, payment


@pytest.fixture
def booking_data():
    return {
        "user_id": 101,
        "route_id": 501,
        "travel_date": DateTime(2026, 12, 10),
        "seats": 2,
        "amount": 1000
    }


# Fixed datetime for predictable time-dependent tests
class FixedDateTime(DateTime):
    @classmethod
    def now(cls, tz=None):
        return cls(2026, 12, 1)


# 1. Successful booking
@pytest.mark.smoke
def test_booking_success(booking_mocks, booking_data):
    service, dao, payment = booking_mocks

    result = service.book_ticket(**booking_data)

    assert result == "Booking successful"
    dao.get_available_seats.assert_called_once_with(
        501, booking_data["travel_date"]
    )
    payment.charge.assert_called_once_with(101, 1000)
    dao.create_booking.assert_called_once_with(**booking_data)


# 2. Payment declined using return_value
@pytest.mark.regression
def test_payment_declined(booking_mocks, booking_data):
    service, dao, payment = booking_mocks
    payment.charge.return_value = False

    result = service.book_ticket(**booking_data)

    assert result == "Booking failed - Payment declined"
    dao.create_booking.assert_not_called()


# 3. Payment exception using side_effect
@pytest.mark.regression
def test_payment_exception(booking_mocks, booking_data):
    service, dao, payment = booking_mocks
    payment.charge.side_effect = PaymentError("Payment provider unavailable")

    result = service.book_ticket(**booking_data)

    assert result == "Booking failed - Payment error"
    dao.create_booking.assert_not_called()


# 4. Database failure using side_effect
@pytest.mark.regression
def test_database_failure(booking_mocks, booking_data):
    service, dao, payment = booking_mocks
    dao.create_booking.side_effect = DatabaseError("Database unavailable")

    result = service.book_ticket(**booking_data)

    assert result == "Booking failed - Database error"
    payment.charge.assert_called_once_with(101, 1000)
    payment.refund.assert_called_once_with(101, 1000)


# 5. Seat availability parameterized tests
@pytest.mark.parametrize(
    "available, requested, expected",
    [
        (10, 2, "Booking successful"),
        (5, 5, "Booking successful"),
        (2, 3, "Booking failed - Not enough seats"),
        (0, 1, "Booking failed - Not enough seats"),
        (1, 1, "Booking successful")
    ]
)
def test_seat_availability(
    booking_mocks, booking_data, available, requested, expected
):
    service, dao, payment = booking_mocks
    dao.get_available_seats.return_value = available
    booking_data["seats"] = requested

    result = service.book_ticket(**booking_data)

    assert result == expected

    if requested > available:
        payment.charge.assert_not_called()
        dao.create_booking.assert_not_called()


# 6. Invalid seat count
@pytest.mark.parametrize("seats", [0, -1, -5])
def test_invalid_seat_count(booking_mocks, booking_data, seats):
    service, dao, payment = booking_mocks
    booking_data["seats"] = seats

    with pytest.raises(ValueError):
        service.book_ticket(**booking_data)

    dao.get_available_seats.assert_not_called()
    payment.charge.assert_not_called()


# 7. Invalid seat type
def test_invalid_seat_type(booking_mocks, booking_data):
    service, dao, payment = booking_mocks
    booking_data["seats"] = "two"

    with pytest.raises(ValueError):
        service.book_ticket(**booking_data)

    payment.charge.assert_not_called()


# 8. Invalid amount
@pytest.mark.parametrize("amount", [0, -100])
def test_invalid_amount(booking_mocks, booking_data, amount):
    service, dao, payment = booking_mocks
    booking_data["amount"] = amount

    with pytest.raises(ValueError):
        service.book_ticket(**booking_data)

    payment.charge.assert_not_called()


# 9. Invalid travel date type
def test_invalid_travel_date_type(booking_mocks, booking_data):
    service, dao, payment = booking_mocks
    booking_data["travel_date"] = "2026-12-10"

    with pytest.raises(ValueError):
        service.book_ticket(**booking_data)

    dao.get_available_seats.assert_not_called()


# 10. Past travel date
def test_past_travel_date(booking_mocks, booking_data):
    service, dao, payment = booking_mocks
    booking_data["travel_date"] = DateTime(2026, 11, 30)

    with patch("booking_service.datetime", FixedDateTime):
        with pytest.raises(ValueError):
            service.book_ticket(**booking_data)

    payment.charge.assert_not_called()


# 11. Today's travel date
def test_today_travel_date(booking_mocks, booking_data):
    service, dao, payment = booking_mocks
    booking_data["travel_date"] = DateTime(2026, 12, 1)

    with patch("booking_service.datetime", FixedDateTime):
        with pytest.raises(ValueError):
            service.book_ticket(**booking_data)

    payment.charge.assert_not_called()


# 12. Future travel date
@pytest.mark.smoke
def test_future_travel_date(booking_mocks, booking_data):
    service, dao, payment = booking_mocks

    with patch("booking_service.datetime", FixedDateTime):
        result = service.book_ticket(**booking_data)

    assert result == "Booking successful"


# 13. Verify payment is not called when seats are unavailable
def test_payment_not_called_when_no_seats(booking_mocks, booking_data):
    service, dao, payment = booking_mocks
    dao.get_available_seats.return_value = 0

    result = service.book_ticket(**booking_data)

    assert result == "Booking failed - Not enough seats"
    payment.charge.assert_not_called()


# 14. Verify DAO is not called to save when payment fails
def test_dao_save_not_called_when_payment_fails(booking_mocks, booking_data):
    service, dao, payment = booking_mocks
    payment.charge.return_value = False

    service.book_ticket(**booking_data)

    dao.create_booking.assert_not_called()


# 15. Verify successful refund is not requested
def test_refund_not_called_on_success(booking_mocks, booking_data):
    service, dao, payment = booking_mocks

    service.book_ticket(**booking_data)

    payment.refund.assert_not_called()


# 16. DAO availability failure
def test_availability_database_failure(booking_mocks, booking_data):
    service, dao, payment = booking_mocks
    dao.get_available_seats.side_effect = DatabaseError("Database unavailable")

    with pytest.raises(DatabaseError):
        service.book_ticket(**booking_data)

    payment.charge.assert_not_called()


# 17. Invalid date raises error
def test_missing_travel_date(booking_mocks, booking_data):
    service, dao, payment = booking_mocks
    booking_data["travel_date"] = None

    with pytest.raises(ValueError):
        service.book_ticket(**booking_data)

    dao.get_available_seats.assert_not_called()
