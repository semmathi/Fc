import sys, time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, date, timedelta
from dao.database_context import DatabaseContext
from dao.customer_service import CustomerService
from dao.restaurant_service import RestaurantService
from dao.menu_item_service import MenuItemService
from dao.rider_service import RiderService
from dao.order_service import OrderService
from dao.order_item_service import OrderItemService
from dao.support_services import PaymentService, DispatchService, DeliveryMonitorService, distance
from exception import *
from dao.report_generator import ReportGenerator
from dao.payout_service import PayoutService
from entity import Customer, Rider

# name: (table, key, editable columns)
TABLES = {
    "customer": ("Customer", "CustomerID", ["FirstName", "LastName", "Phone", "Address"]),
    "restaurant": ("Restaurant", "RestaurantID", ["Name", "Cuisine", "City", "CapacityPerHour"]),
    "menu_item": ("MenuItem", "ItemID", ["RestaurantID", "ItemName", "Price"]),
    "rider": ("Rider", "RiderID", ["FirstName", "LastName", "VehicleType", "Status"]),
    "order": ("Order", "OrderID", ["CustomerID", "RestaurantID", "RiderID", "Status"]),
    "order_item": ("OrderItem", "OrderItemID", ["OrderID", "ItemID", "Quantity"]),
}

def num(prompt): return int(input(prompt + ": "))

def read_cart():
    text = input("Items as itemId:qty, comma separated (e.g. 1:2,11:1): ")
    return {int(a): int(b) for a, b in (p.split(":") for p in text.split(",") if p.strip())}

def show(rows):
    for row in rows: print(" | ".join(f"{k}={v}" for k, v in row.items()))
    print(f"({len(rows)} rows)")

class MainModule:
    def __init__(self):
        self.db = DatabaseContext()
        self.services = {"customer": CustomerService(), "restaurant": RestaurantService(),
                         "menu_item": MenuItemService(), "rider": RiderService(),
                         "order": OrderService(), "order_item": OrderItemService()}
        self.dispatch, self.reports = DispatchService(self.db), ReportGenerator()
        self.payouts = PayoutService(self.db)

    def crud(self, name):
        service, (_, key, columns) = self.services[name], TABLES[name]
        print("\n========== MANAGEMENT MENU ==========")
        print("1. Get by ID")
        print("2. Get all")
        print("3. Add")
        print("4. Update")
        print("5. Delete")
        print("=====================================")
        choice = input("Enter your choice: ").strip()
        if choice == "1": show([getattr(service, f"get_{name}_by_id")(num(key))])
        elif choice == "2": show(getattr(service, f"get_all_{name}s")())
        elif choice == "3" and name == "order":
            print("Order id, status, total:", service.add_order(
                {"CustomerID": num("CustomerID"), "RestaurantID": num("RestaurantID"), "Items": read_cart(),
                 "Payment": input("Payment (card / fail): ")}))
        elif choice == "3":
            data = {c: input(c + ": ") for c in columns}
            data = {k: int(v) if k.endswith("ID") or k == "Quantity" else v for k, v in data.items()}
            print("Added id", getattr(service, f"add_{name}")(data))   
        elif choice == "4":
            id_ = num(key)
            old = getattr(service, f"get_{name}_by_id")(id_)
            data = {c: input(f"{c} [{old[c]}]: ") or old[c] for c in columns}
            data = {k: int(v) if v is not None and (k.endswith("ID") or k == "Quantity") else v for k, v in data.items()}
            getattr(service, f"update_{name}")({key: id_, **data})
            print("Updated")
        elif choice == "5":
            getattr(service, f"delete_{name}")(num(key))
            print("Deleted")     
    def domain(self):
        print("\n========== DOMAIN OPERATIONS ==========")
        print("1. Auto assign rider")
        print("2. Complete delivery")
        print("3. Update price")
        print("4. Check timeouts")
        print("5. Polymorphism demo")
        print("6. Order total")
        print("7. Item subtotal")
        print("8. Restaurant accepts order?")
        print("9. Rider accepts order")
        print("10. Customer places order")
        print("=======================================")
        choice = input("Enter your choice: ").strip()
        if choice == "1":
            order_id = num("OrderID")
            order = self.services["order"].get_order_by_id(order_id)
            print("Assigned rider", self.dispatch.auto_assign(order_id, self.match_riders(order["RestaurantID"])))
        elif choice == "2":
            self.services["order"].mark_delivered(num("OrderID"))
            print("Delivered")
        elif choice == "3":
            item = self.services["menu_item"].get_menu_item_by_id(num("ItemID"))
            self.services["menu_item"].update_price(item["ItemID"], float(input("New price: ")))
            print("Price updated")
        elif choice == "4":
            ids = DeliveryMonitorService().escalate_timeouts(self.db)
            print("No late orders" if not ids else f"Escalated orders {ids}; dispatcher intervention required")
        elif choice == "5":
            for person in [Customer(1, "Asha", "K", "900", "Adyar"), Rider(1, "Ravi", "S")]:
                print(person.describe())    
        elif choice == "6": print("Total:", self.services["order"].calculate_total(num("OrderID")))
        elif choice == "7": print("Subtotal:", self.services["order_item"].subtotal(num("OrderItemID")))
        elif choice == "8": print("Accepts:", self.services["restaurant"].accept_order(num("RestaurantID")))
        elif choice == "9":
            self.services["rider"].accept_order(num("RiderID"), num("OrderID"))
            print("Assigned")
        elif choice == "10":
            print("Order:", self.services["customer"].place_order(num("CustomerID"), num("RestaurantID"), read_cart()))
    def payout_menu(self):
        print("\n========== WEEKLY PAYOUTS ==========")
        print("1. Generate weekly payout")
        print("2. View payout history")
        print("====================================")
        choice = input("Enter your choice: ").strip()
        restaurant_id = num("RestaurantID")
        if choice == "1":
            week = input("Week starting Monday (YYYY-MM-DD, blank=current week): ").strip() or None
            result = self.payouts.generate_weekly_payout(restaurant_id, week)
            print("Auditable payout generated:", result)
        elif choice == "2":
            show(self.payouts.get_payout_history(restaurant_id)) 
    def report(self):
        orders, r = self.db.all("Order"), self.reports
        print("Top items (id, qty):", r.get_top_selling_items(self.db.all("OrderItem"), 5))
        print("Busiest (restaurant, orders):", r.get_busiest_restaurants(orders, 5))
        print("Avg delivery minutes:", r.get_average_delivery_time_by_restaurant(orders))
        print("Idle riders:", [x["RiderID"] for x in r.get_idle_riders(self.db.all("Rider"))])
        print("Revenue:", {k: float(v) for k, v in r.get_revenue_by_restaurant(orders).items()})
        print("Frequent customers:", r.get_frequent_customers(orders, 5))

    def match_riders(self, restaurant_id):
        """Parallel rider matching: rank by distance, then load."""
        restaurant = self.services["restaurant"].get_restaurant_by_id(restaurant_id)
        def score(r):
            load = len(self.db.all("Order", RiderID=r["RiderID"], Status="Assigned"))
            return distance(r, restaurant), load, r["RiderID"]
        with ThreadPoolExecutor(max_workers=5) as pool:
            return [s[2] for s in sorted(pool.map(score, self.db.all("Rider", Status="Available")))] 
    def concurrency(self):
        print("\n========== CONCURRENCY OPTIONS ==========")
        print("1. Rider matching")
        print("2. Multi-restaurant order")
        print("3. Scheduled ETA recalculation")
        print("4. Dashboard")
        print("=========================================")
        choice = input("Enter your choice: ").strip()
        if choice == "2":
            customer = num("CustomerID")
            carts = {}
            for _ in range(num("How many restaurants")):
                rid = num("RestaurantID")
                carts[rid] = read_cart()
        else:
            restaurant = num("RestaurantID") if choice in ("1", "4") else None
        print("Before:", datetime.now().time())
        if choice == "1": print("Riders, best first:", self.match_riders(restaurant))
        else:
            with ThreadPoolExecutor(max_workers=4) as pool:
                if choice == "2":
                    futures = {r: pool.submit(self.services["order"].place_order, customer, r, c) for r, c in carts.items()}
                    for r, f in futures.items():
                        try: print(f"Restaurant {r}:", f.result())
                        except Exception as e: print(f"Restaurant {r} failed: {e}")
                elif choice == "3":
                    averages = self.reports.get_average_delivery_time_by_restaurant(self.db.all("Order"))
                    active = self.db.all("Order", Status="Placed") + self.db.all("Order", Status="Assigned")
                    def recalculate_eta(order):
                        average_minutes = averages.get(order["RestaurantID"], 30)
                        elapsed = max(0, (datetime.now() - order["OrderDate"]).total_seconds() / 60)
                        remaining = max(0, average_minutes - elapsed)
                        estimated_at = datetime.now() + timedelta(minutes=remaining)
                        self.db.update("Order", "OrderID", order["OrderID"],
                                       {"EstimatedDeliveryAt": estimated_at})
                        return order["OrderID"], estimated_at
                    interval = 60
                    print(f"ETA refresh runs every {interval}s. Press Ctrl+C to stop.")
                    try:
                        while True:
                            active = self.db.all("Order", Status="Placed") + self.db.all("Order", Status="Assigned")
                            estimates = list(pool.map(recalculate_eta, active))
                            print(datetime.now().isoformat(timespec="seconds"), "Persisted ETAs:", estimates)
                            time.sleep(interval)
                    except KeyboardInterrupt:
                        print("ETA scheduler stopped")
                elif choice == "4":
                    queue = pool.submit(self.db.queue_size, restaurant)
                    riders = pool.submit(self.db.all, "Order", RestaurantID=restaurant, Status="Assigned")
                    orders = pool.submit(self.db.all, "Order", RestaurantID=restaurant)
                    today = [o for o in orders.result() if o["OrderDate"].date() == date.today()]
                    print("Queue:", queue.result(), "| Active riders:", len({o["RiderID"] for o in riders.result()}),
                          "| Today's revenue:", sum(self.reports.get_revenue_by_restaurant(today).values()))
        print("After:", datetime.now().time())                  
    def run(self):
        names = dict(zip("123456", TABLES))

        while True:
            print("\n======================================")
            print("             FOOD EXPRESS")
            print("======================================")
            print("1. Customers")
            print("2. Restaurants")
            print("3. Menu Items")
            print("4. Riders")
            print("5. Orders")
            print("6. Order Items")
            print("--------------------------------------")
            print("7. Domain Operations")
            print("8. Reports")
            print("9. Concurrency")
            print("10. Weekly Payouts")
            print("0. Exit")
            print("======================================")

            try:
                choice = input("Enter your choice: ").strip()

                if choice == "0":
                    print("Thank you for using FoodExpress!")
                    break
                elif choice in names:
                    self.crud(names[choice])
                elif choice == "7":
                    self.domain()
                elif choice == "8":
                    self.report()
                elif choice == "9":
                    self.concurrency()
                elif choice == "10":
                    self.payout_menu()
                else:
                    print("Invalid choice. Please try again.")

            except (KeyboardInterrupt, EOFError):
                print("\nExiting FoodExpress...")
                break
            except Exception as e:
                print(f"{type(e).__name__}: {e}")

def main():
    if "--init" in sys.argv:
        DatabaseContext().initialise()
        print("Database FoodExpressDB created with sample data")
    else:
        MainModule().run()

if __name__ == "__main__":
    main()
