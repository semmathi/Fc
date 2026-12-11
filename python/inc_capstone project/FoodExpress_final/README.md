# FoodExpress v5 (Python + MySQL)

Console-based Hexaware FoodExpress case-study implementation. Requires **Python 3.13** and MySQL 8.

## Setup
1. Create/activate a Python 3.13 virtual environment.
2. Install dependencies: `pip install -r requirements.txt`.
3. Set MySQL host, port, user, password and database in `db.properties`. Do not commit real credentials.
4. Initialise the schema and sample data: `python -m main.main_module --init`. **WARNING:** `sql/schema.sql` drops and recreates `FoodExpressDB`; back up data first.
5. Run: `python -m main.main_module`.
6. Run tests: `python -m unittest discover -s tests -v`.

## Added in v5
- Weekly restaurant payout calculation from delivered orders, with generated payout history and a unique restaurant/week audit record. No commission rate is assumed because the case study does not specify one.
- Main-menu option 10 for generating and viewing weekly payouts.
- Empty-order and restaurant queue constructor validation.
- Explicit timeout escalation by marking overdue orders `Escalated` for dispatcher intervention.
- Continuous ETA recalculation persisted to `Order.EstimatedDeliveryAt` on a fixed 60-second interval using a fixed thread pool; press Ctrl+C to stop.
- Dedicated not-found exception types for entity lookups and safer report handling for missing timestamps.

## Payout rule
The case study asks for weekly restaurant payouts but does not specify a commission or deduction rate. v5 therefore calculates the payout as the sum of `TotalAmount` for orders with `Status='Delivered'` in the selected Monday-to-Sunday week. If a commission is later specified by the trainer, add it as a configurable business rule rather than hard-coding an invented percentage.

## Notes
- `db.properties` contains local connection settings; keep the actual password private.
- SQL values are parameterised. Table/column identifiers passed to the generic database helper must remain fixed application constants.
- Database-backed functionality requires a running MySQL server and the schema to be initialised.
