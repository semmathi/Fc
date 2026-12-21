USE SupplyChainDB;
GO
-- All demo accounts use password: ChangeMe123! (salted PBKDF2-HMAC-SHA256).
DECLARE @demo_hash VARCHAR(255)='00112233445566778899aabbccddeeff$8e69a329569ee604b9fcad8373ab6db1d34e8306e7350066e88936b06cd636b2';
INSERT INTO dbo.[user](username,[password],full_name,[role],is_active) VALUES
('dispatcher1',@demo_hash,'Demo Dispatcher','DISPATCHER',1),
('hubop1',@demo_hash,'Demo Hub Operator','HUB_OPERATOR',1),
('customer1',@demo_hash,'Arun Kumar','CUSTOMER',1),
('customer2',@demo_hash,'Priya S','CUSTOMER',1),
('customer3',@demo_hash,'Karthik R','CUSTOMER',1),
('customer4',@demo_hash,'Meena V','CUSTOMER',1),
('customer5',@demo_hash,'Nila M','CUSTOMER',1);
INSERT INTO dbo.contact(phone,alt_phone,email) VALUES
('9000000001',NULL,'dispatcher@example.com'),('9000000002',NULL,'hubop@example.com'),
('9000000003',NULL,'customer1@example.com'),('9000000004',NULL,'customer2@example.com'),
('9000000005',NULL,'customer3@example.com'),('9000000006',NULL,'customer4@example.com'),
('9000000007',NULL,'customer5@example.com'),('9000000008',NULL,'swift@example.com'),
('9000000009',NULL,'reliable@example.com'),('9000000010',NULL,'metro@example.com'),
('9000000011',NULL,'coastal@example.com'),('9000000012',NULL,'national@example.com'),
('9000000013',NULL,'chennaihub@example.com'),('9000000014',NULL,'tambaramhub@example.com'),
('9000000015',NULL,'guindyhub@example.com'),('9000000016',NULL,'ambatturhub@example.com'),
('9000000017',NULL,'chengalpattuhub@example.com');
INSERT INTO dbo.customer(user_id,contact_id) VALUES (3,3),(4,4),(5,5),(6,6),(7,7);
INSERT INTO dbo.address(street,city,[state],pincode,customer_id) VALUES
('10 Sample Road','Chennai','Tamil Nadu','600001',1),
('22 Market Street','Tambaram','Tamil Nadu','600045',2),
('5 Lake View','Guindy','Tamil Nadu','600032',3),
('18 North Street','Ambattur','Tamil Nadu','600053',4),
('7 Station Road','Chengalpattu','Tamil Nadu','603001',5);
INSERT INTO dbo.carrier([name],contact_id,is_fragile_certified) VALUES
('Swift Logistics',8,1),('Reliable Freight',9,0),('Metro Cargo',10,1),('Coastal Movers',11,0),('National Express',12,1);
INSERT INTO dbo.hub([name],city,contact_id) VALUES
('Chennai Central Hub','Chennai',13),('Tambaram Distribution Hub','Tambaram',14),
('Guindy Transit Hub','Chennai',15),('Ambattur Logistics Hub','Ambattur',16),
('Chengalpattu Regional Hub','Chengalpattu',17);
INSERT INTO dbo.weight_slab(min_weight,max_weight,rate) VALUES
(0,5,75),(5,10,125),(10,25,225),(25,50,400),(50,100,700),(100,100000,1200);
-- 15 transaction rows across five customers.
INSERT INTO dbo.customer_order(weight_kg,is_fragile,address_id) VALUES
(2.50,0,1),(4.00,1,1),(6.00,0,1),
(1.25,1,2),(8.00,0,2),(3.50,0,2),
(12.00,0,3),(2.00,1,3),(5.00,0,3),
(7.25,0,4),(9.50,1,4),(1.75,0,4),
(15.00,0,5),(2.25,1,5),(4.75,0,5);
-- Five shipments demonstrate the shipment/order junction. All ETAs are in the future.
INSERT INTO dbo.shipment(eta,status,freight_charge,carrier_id,origin_hub_id,destination_hub_id) VALUES
(DATEADD(day,2,SYSDATETIME()),'CREATED',0,1,1,2),
(DATEADD(day,3,SYSDATETIME()),'CREATED',0,3,2,3),
(DATEADD(day,2,SYSDATETIME()),'CREATED',0,2,3,4),
(DATEADD(day,4,SYSDATETIME()),'CREATED',0,5,4,5),
(DATEADD(day,3,SYSDATETIME()),'CREATED',0,4,5,1);
INSERT INTO dbo.shipment_order(order_id,shipment_id,allocated_weight_kg) VALUES
(1,1,2.50),(2,1,4.00),(4,2,1.25),(5,2,8.00),(7,3,12.00),
(10,4,7.25),(13,5,15.00);
GO

USE SupplyChainDB;
GO

SELECT 'Users' AS TableName, COUNT(*) AS Total FROM dbo.[user]
UNION ALL
SELECT 'Contacts', COUNT(*) FROM dbo.contact
UNION ALL
SELECT 'Customers', COUNT(*) FROM dbo.customer
UNION ALL
SELECT 'Addresses', COUNT(*) FROM dbo.address
UNION ALL
SELECT 'Carriers', COUNT(*) FROM dbo.carrier
UNION ALL
SELECT 'Hubs', COUNT(*) FROM dbo.hub
UNION ALL
SELECT 'Weight Slabs', COUNT(*) FROM dbo.weight_slab
UNION ALL
SELECT 'Shipments', COUNT(*) FROM dbo.shipment
UNION ALL
SELECT 'Orders', COUNT(*) FROM dbo.customer_order
UNION ALL
SELECT 'Shipment Orders', COUNT(*) FROM dbo.shipment_order
UNION ALL
SELECT 'Scans', COUNT(*) FROM dbo.scan
UNION ALL
SELECT 'Exceptions', COUNT(*) FROM dbo.exception_case;


GO

/* ===============================================================
   DEMONSTRATION SCENARIOS
   =============================================================== */

USE SupplyChainDB;
GO

DECLARE @demo_now DATETIME2(0) = SYSDATETIME();

-- Set realistic creation times and ETAs for the five shipments.
-- Shipment 3 is intentionally overdue by more than 24 hours.

UPDATE dbo.shipment
SET created_at = DATEADD(hour, -5, @demo_now),
    eta = DATEADD(day, 1, @demo_now)
WHERE id = 1;

UPDATE dbo.shipment
SET created_at = DATEADD(hour, -3, @demo_now),
    eta = DATEADD(day, 2, @demo_now)
WHERE id = 2;

UPDATE dbo.shipment
SET created_at = DATEADD(day, -3, @demo_now),
    eta = DATEADD(hour, -30, @demo_now)
WHERE id = 3;

UPDATE dbo.shipment
SET created_at = DATEADD(hour, -5, @demo_now),
    eta = DATEADD(day, 2, @demo_now)
WHERE id = 4;

UPDATE dbo.shipment
SET created_at = DATEADD(hour, -1, @demo_now),
    eta = DATEADD(day, 3, @demo_now)
WHERE id = 5;


-- SHIPMENT 1: Completed and delivered on time.
-- Demonstrates shipment tracking and reports R1 and R2.

UPDATE dbo.shipment
SET status = 'DELIVERED'
WHERE id = 1;

INSERT INTO dbo.scan
(shipment_id, hub_id, event_type, scan_time, scanned_by)
VALUES
(1, 1, 'DEPARTED', DATEADD(hour, -4, @demo_now), 2),
(1, 2, 'ARRIVED', DATEADD(hour, -3, @demo_now), 2),
(1, 2, 'OUT_FOR_DELIVERY', DATEADD(hour, -2, @demo_now), 2),
(1, 2, 'DELIVERED', DATEADD(hour, -1, @demo_now), 2);


-- SHIPMENT 2: In transit and arrived at destination hub.
-- Ready for the next scan: OUT_FOR_DELIVERY.

UPDATE dbo.shipment
SET status = 'IN_TRANSIT'
WHERE id = 2;

INSERT INTO dbo.scan
(shipment_id, hub_id, event_type, scan_time, scanned_by)
VALUES
(2, 2, 'DEPARTED', DATEADD(hour, -2, @demo_now), 2),
(2, 3, 'ARRIVED', DATEADD(hour, -1, @demo_now), 2);


-- SHIPMENT 3: Delayed by more than 24 hours.
-- Creates an OPEN DELAY exception for demonstration.

UPDATE dbo.shipment
SET status = 'IN_TRANSIT'
WHERE id = 3;

INSERT INTO dbo.scan
(shipment_id, hub_id, event_type, scan_time, scanned_by)
VALUES
(3, 3, 'DEPARTED', DATEADD(day, -2, @demo_now), 2);

INSERT INTO dbo.exception_case
(shipment_id, exception_type, reason, status, opened_at)
VALUES
(3, 'DELAY',
 'Shipment is more than 24 hours past its expected delivery time.',
 'OPEN',
 DATEADD(hour, -6, @demo_now));


-- SHIPMENT 4: Arrived at destination and out for delivery.

UPDATE dbo.shipment
SET status = 'OUT_FOR_DELIVERY'
WHERE id = 4;

INSERT INTO dbo.scan
(shipment_id, hub_id, event_type, scan_time, scanned_by)
VALUES
(4, 4, 'DEPARTED', DATEADD(hour, -4, @demo_now), 2),
(4, 5, 'ARRIVED', DATEADD(hour, -2, @demo_now), 2),
(4, 5, 'OUT_FOR_DELIVERY', DATEADD(hour, -1, @demo_now), 2);


-- SHIPMENT 5: Remains CREATED.
-- Its allocated 15 kg order is ready for freight calculation.
-- Expected freight: Rs. 225 (10-25 kg slab).


-- Add one resolved exception to demonstrate exception reporting.

INSERT INTO dbo.exception_case
(shipment_id, exception_type, reason, status,
 opened_at, resolved_at, resolution_note, resolved_by)
VALUES
(3, 'WEATHER',
 'Temporary weather disruption reported on the route.',
 'RESOLVED',
 DATEADD(day, -2, @demo_now),
 DATEADD(day, -1, @demo_now),
 'Route checked and shipment movement resumed.',
 1);

GO


/* ===============================================================
   VERIFY DEMONSTRATION DATA
   =============================================================== */

USE SupplyChainDB;
GO

-- 1. Shipment status, ETA and freight charges
SELECT
    id AS ShipmentID,
    status AS ShipmentStatus,
    eta AS ExpectedDelivery,
    freight_charge AS FreightCharge
FROM dbo.shipment
ORDER BY id;


-- 2. Shipment tracking history
SELECT
    shipment_id AS ShipmentID,
    event_type AS ScanEvent,
    hub_id AS HubID,
    scan_time AS ScanTime
FROM dbo.scan
ORDER BY shipment_id, scan_time;


-- 3. Exception cases
SELECT
    id AS ExceptionID,
    shipment_id AS ShipmentID,
    exception_type AS ExceptionType,
    status AS ExceptionStatus,
    reason AS Reason
FROM dbo.exception_case
ORDER BY id;

GO

USE SupplyChainDB;
GO

SELECT
    s.id AS ShipmentID,
    s.status AS Status,
    SUM(so.allocated_weight_kg) AS TotalWeightKg,
    s.freight_charge AS CurrentFreight
FROM dbo.shipment s
JOIN dbo.shipment_order so
    ON s.id = so.shipment_id
GROUP BY s.id, s.status, s.freight_charge
ORDER BY s.id;


SELECT id, freight_charge
FROM dbo.shipment
ORDER BY id;


SELECT id, status, freight_charge
FROM dbo.shipment
ORDER BY id;


SELECT
    id,
    shipment_id,
    exception_type,
    status,
    resolution_note,
    opened_at,
    resolved_at
FROM dbo.exception_case
ORDER BY id;

SELECT id, status, freight_charge
FROM dbo.shipment
WHERE id = 2;

SELECT shipment_id, hub_id, event_type, scan_time
FROM dbo.scan
WHERE shipment_id = 2
ORDER BY scan_time;