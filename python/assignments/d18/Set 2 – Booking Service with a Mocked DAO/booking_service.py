
from datetime import datetime


class BookingError(Exception):
    pass


class PaymentError(Exception):
    pass


class DatabaseError(Exception):
    pass


class BookingService:
    def __init__(self, booking_dao, payment_gateway):
        self.booking_dao = booking_dao
        self.payment_gateway = payment_gateway

    def book_ticket(self, user_id, route_id, travel_date, seats, amount):
        if not isinstance(travel_date, datetime):
            raise ValueError("Travel date must be a datetime value")

        if travel_date.date() <= datetime.now().date():
            raise ValueError("Travel date must be in the future")

        if not isinstance(seats, int) or isinstance(seats, bool) or seats <= 0:
            raise ValueError("Seat count must be a positive integer")

        if amount <= 0:
            raise ValueError("Amount must be greater than zero")

        available_seats = self.booking_dao.get_available_seats(
            route_id, travel_date
        )

        if seats > available_seats:
            return "Booking failed - Not enough seats"

        try:
            payment_success = self.payment_gateway.charge(user_id, amount)
        except PaymentError:
            return "Booking failed - Payment error"

        if not payment_success:
            return "Booking failed - Payment declined"

        try:
            self.booking_dao.create_booking(
                user_id, route_id, travel_date, seats, amount
            )
        except DatabaseError:
            self.payment_gateway.refund(user_id, amount)
            return "Booking failed - Database error"

        return "Booking successful"
