# Supply Chain Shipment Tracking and Exception Manager

Python 3.13 console application using Microsoft SQL Server (T-SQL) for operational data and MongoDB for the activity log. The implementation follows the approved case-study specification and the supplied ER/user-story design, with the agreed corrections.

## Features
- Role-based login: CUSTOMER, DISPATCHER, HUB_OPERATOR. Customer registration, multiple delivery addresses and order placement.
- Shipment creation, order-to-shipment many-to-many allocation, fragile-carrier validation and shipment scan history.
- Shipment lifecycle: CREATED -> IN_TRANSIT -> OUT_FOR_DELIVERY -> DELIVERED, with valid scan transitions enforced.
- Freight from the sum of allocated weights and matching weight slab; amounts use `Decimal`/SQL `DECIMAL`.
- Delay discovery and automatic exception creation when ETA is exceeded by more than 24 hours.
- Exception opening/resolution, three SQL reports and MongoDB activity logging.

## Project layout
`entity/`, `dao/`, `exception/`, `util/`, `main/`, `tests/`, `sql/`. The ER diagram is in `sql/ER_DIAGRAM.md`. Each package contains `__init__.py`. Entity classes contain data only; database/business operations live in the DAO/service layer.

## Setup
1. Install Python 3.13, Microsoft SQL Server, MongoDB and Microsoft ODBC Driver 18 for SQL Server.
2. Create a virtual environment and install dependencies:
   ```bash
   python -m venv .venv
   # Windows: .venv\Scripts\activate
   # macOS/Linux: source .venv/bin/activate
   pip install -r requirements.txt
   ```
3. Copy `config.example.ini` to `config.ini`; enter your SQL Server and MongoDB settings. Never commit `config.ini`.
4. In SQL Server Management Studio, run `sql/01_create_tables.sql`, then `sql/02_sample_data.sql`, then `sql/03_reports.sql`.
5. Start the console: `python -m main.main_module`.
6. Run unit tests: `python -m unittest discover -s tests -v`.

## Demo accounts
The seed script creates `dispatcher1` and `hubop1` with password `ChangeMe123!`. Change these immediately for any non-demo use. A sample customer is also seeded; its password is `ChangeMe123!`.

## Assumptions and design decisions
- The user-provided ER model is retained where compatible. `customer_order.shipment_id` is removed and `shipment_order` is introduced as the mandatory M:M junction. It stores `allocated_weight_kg` and `assigned_at`.
- Orders may be split across shipments. Each allocation is positive; repeated allocations to the same shipment accumulate, and cumulative allocations across all shipments may not exceed the order's original weight. Freight weight is the sum of allocations in that shipment. Remaining unallocated order weight is permitted.
- ETA is stored as `DATETIME2`, not `DATE`, so the 24-hour delay rule can be evaluated precisely.
- The lifecycle uses exactly `CREATED`, `IN_TRANSIT`, `OUT_FOR_DELIVERY`, `DELIVERED`, with `ARRIVED` scans recorded as events while the shipment remains `IN_TRANSIT`. The scan event `OUT_FOR_DELIVERY` is added to support the stated lifecycle. A delay is an exception condition, not a lifecycle status.
- `DEPARTED` sets `IN_TRANSIT`; `ARRIVED` records a hub arrival while keeping the shipment `IN_TRANSIT`; destination `OUT_FOR_DELIVERY` sets `OUT_FOR_DELIVERY`; destination `DELIVERED` sets `DELIVERED`. Initial departure must be from the origin; a later departure requires an arrival at that same hub; out-for-delivery requires an arrival at the destination; delivery must occur at the destination.
- A carrier's fragile certification is stored on `carrier`.
- `exception_type` is stored on exception cases to support report R3.
- To preserve 3NF, the customer name is stored once in `user.full_name` (the `customer` row references its login), and an order stores `address_id` rather than duplicating `customer_id`; the owning customer is derived through `address.customer_id`. The service validates address ownership when placing an order.
- MongoDB activity logging is best-effort: if MongoDB is unavailable, the committed SQL operation remains successful and a warning is printed. This avoids an inconsistent outcome where SQL commits but the console reports a failed business operation.
- Passwords are stored as salted PBKDF2-HMAC-SHA256 hashes; the sample password is for local demonstration only.
- AI assistance was used during implementation; review and understand the code before submission.

## Notes
The SQL scripts target Microsoft SQL Server. The application cannot be fully integration-tested without a configured SQL Server and MongoDB instance. Twenty-three unit tests cover the pure business rules without requiring either database. The SQL Server/MongoDB integration path still needs to be exercised after local services and credentials are configured.
