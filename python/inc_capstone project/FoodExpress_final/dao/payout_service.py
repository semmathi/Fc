"""Auditable weekly restaurant payout calculations."""
from datetime import date, timedelta
from decimal import Decimal
from exception import RestaurantNotFoundError, PayoutAlreadyExistsError

class PayoutService:
    def __init__(self, db):
        self.db = db

    @staticmethod
    def _week_bounds(week_start=None):
        start = week_start or (date.today() - timedelta(days=date.today().weekday()))
        if isinstance(start, str):
            start = date.fromisoformat(start)
        if start.weekday() != 0:
            raise ValueError("week_start must be a Monday")
        return start, start + timedelta(days=6)

    def calculate_weekly_payout(self, restaurant_id, week_start=None):
        """Calculate payout from delivered orders only; no undocumented commission is deducted."""
        start, end = self._week_bounds(week_start)
        if not self.db.all("Restaurant", RestaurantID=restaurant_id):
            raise RestaurantNotFoundError(f"Restaurant {restaurant_id} not found")
        summary = self.db.delivered_summary(restaurant_id, start, end)
        gross = Decimal(str(summary["gross_amount"] or 0)).quantize(Decimal("0.01"))
        return {"RestaurantID": restaurant_id, "WeekStart": start, "WeekEnd": end,
                "OrderCount": int(summary["order_count"]), "GrossAmount": gross,
                "PayoutAmount": gross}

    def generate_weekly_payout(self, restaurant_id, week_start=None):
        payout = self.calculate_weekly_payout(restaurant_id, week_start)
        existing = self.db.payout_history(restaurant_id, payout["WeekStart"])
        if existing:
            raise PayoutAlreadyExistsError(
                f"Payout already generated for restaurant {restaurant_id}, week {payout['WeekStart']}")
        payout_id = self.db.insert("RestaurantPayout", {
            "RestaurantID": payout["RestaurantID"], "WeekStart": payout["WeekStart"],
            "WeekEnd": payout["WeekEnd"], "OrderCount": payout["OrderCount"],
            "GrossAmount": payout["GrossAmount"], "PayoutAmount": payout["PayoutAmount"],
            "Status": "GENERATED"})
        return {"PayoutID": payout_id, **payout, "Status": "GENERATED"}

    def get_payout_history(self, restaurant_id=None):
        return self.db.payout_history(restaurant_id)
