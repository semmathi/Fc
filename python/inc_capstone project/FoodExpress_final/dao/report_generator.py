from collections import Counter, defaultdict
from datetime import datetime, timedelta

class ReportGenerator:
    def get_top_selling_items(self, items, top_n):
        totals = Counter()
        for i in items: totals[i["ItemID"]] += i["Quantity"]
        return totals.most_common(top_n)

    def get_busiest_restaurants(self, orders, top_n):
        return Counter(o["RestaurantID"] for o in orders).most_common(top_n)

    def get_average_delivery_time_by_restaurant(self, orders):
        times = defaultdict(list)
        for o in orders:
            if o.get("Status") == "Delivered" and o.get("DeliveredAt") and o.get("OrderDate"):
                times[o["RestaurantID"]].append((o["DeliveredAt"] - o["OrderDate"]).total_seconds() / 60)
        return {r: round(sum(t) / len(t), 1) for r, t in times.items()}

    def get_idle_riders(self, riders, idle_minutes=30):
        limit = datetime.now() - timedelta(minutes=idle_minutes)
        return [r for r in riders if (r.get("Status") or "").upper() == "AVAILABLE" and r.get("AvailableSince") and r["AvailableSince"] < limit]

    def get_revenue_by_restaurant(self, orders):
        totals = defaultdict(int)
        for o in orders:
            if o["Status"] not in ("PendingPayment", "Queued"):
                totals[o["RestaurantID"]] += o["TotalAmount"] or 0
        return dict(totals)

    def get_frequent_customers(self, orders, min_orders):
        counts = Counter(o["CustomerID"] for o in orders)
        return {c: n for c, n in counts.items() if n > min_orders}
