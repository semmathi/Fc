IF DB_ID('SupplyChainDB') IS NULL CREATE DATABASE SupplyChainDB;
GO
USE SupplyChainDB;
GO
IF OBJECT_ID('dbo.exception_case','U') IS NOT NULL DROP TABLE dbo.exception_case;
IF OBJECT_ID('dbo.scan','U') IS NOT NULL DROP TABLE dbo.scan;
IF OBJECT_ID('dbo.shipment_order','U') IS NOT NULL DROP TABLE dbo.shipment_order;
IF OBJECT_ID('dbo.customer_order','U') IS NOT NULL DROP TABLE dbo.customer_order;
IF OBJECT_ID('dbo.shipment','U') IS NOT NULL DROP TABLE dbo.shipment;
IF OBJECT_ID('dbo.weight_slab','U') IS NOT NULL DROP TABLE dbo.weight_slab;
IF OBJECT_ID('dbo.hub','U') IS NOT NULL DROP TABLE dbo.hub;
IF OBJECT_ID('dbo.carrier','U') IS NOT NULL DROP TABLE dbo.carrier;
IF OBJECT_ID('dbo.address','U') IS NOT NULL DROP TABLE dbo.address;
IF OBJECT_ID('dbo.customer','U') IS NOT NULL DROP TABLE dbo.customer;
IF OBJECT_ID('dbo.contact','U') IS NOT NULL DROP TABLE dbo.contact;
IF OBJECT_ID('dbo.[user]','U') IS NOT NULL DROP TABLE dbo.[user];
GO
CREATE TABLE dbo.[user](id INT IDENTITY(1,1) PRIMARY KEY, username VARCHAR(45) NOT NULL UNIQUE, [password] VARCHAR(255) NOT NULL, full_name VARCHAR(60) NOT NULL, [role] VARCHAR(20) NOT NULL CHECK ([role] IN ('CUSTOMER','DISPATCHER','HUB_OPERATOR')), is_active BIT NOT NULL CONSTRAINT DF_user_active DEFAULT 1);
CREATE TABLE dbo.contact(id INT IDENTITY(1,1) PRIMARY KEY, phone VARCHAR(15) NOT NULL UNIQUE, alt_phone VARCHAR(15) NULL, email VARCHAR(80) NULL);
CREATE TABLE dbo.customer(id INT IDENTITY(1,1) PRIMARY KEY, user_id INT NOT NULL UNIQUE REFERENCES dbo.[user](id), contact_id INT NOT NULL UNIQUE REFERENCES dbo.contact(id));
CREATE TABLE dbo.address(id INT IDENTITY(1,1) PRIMARY KEY, street VARCHAR(120) NOT NULL, city VARCHAR(45) NOT NULL, [state] VARCHAR(45) NOT NULL, pincode VARCHAR(10) NOT NULL, customer_id INT NOT NULL REFERENCES dbo.customer(id));
CREATE TABLE dbo.carrier(id INT IDENTITY(1,1) PRIMARY KEY, [name] VARCHAR(60) NOT NULL UNIQUE, contact_id INT NOT NULL UNIQUE REFERENCES dbo.contact(id), is_fragile_certified BIT NOT NULL CONSTRAINT DF_carrier_fragile DEFAULT 0);
CREATE TABLE dbo.hub(id INT IDENTITY(1,1) PRIMARY KEY, [name] VARCHAR(60) NOT NULL UNIQUE, city VARCHAR(45) NOT NULL, contact_id INT NOT NULL UNIQUE REFERENCES dbo.contact(id));
CREATE TABLE dbo.weight_slab(id INT IDENTITY(1,1) PRIMARY KEY, min_weight DECIMAL(8,2) NOT NULL, max_weight DECIMAL(8,2) NOT NULL, rate DECIMAL(10,2) NOT NULL CHECK(rate>=0), CONSTRAINT CK_weight_slab_min CHECK(min_weight>=0), CONSTRAINT CK_weight_slab_range CHECK(max_weight>min_weight), CONSTRAINT UQ_weight_slab_min UNIQUE(min_weight));
CREATE TABLE dbo.shipment(id INT IDENTITY(1,1) PRIMARY KEY, created_at DATETIME2(0) NOT NULL CONSTRAINT DF_shipment_created DEFAULT SYSDATETIME(), eta DATETIME2(0) NOT NULL, status VARCHAR(20) NOT NULL CONSTRAINT DF_shipment_status DEFAULT 'CREATED' CHECK(status IN ('CREATED','IN_TRANSIT','OUT_FOR_DELIVERY','DELIVERED')), freight_charge DECIMAL(10,2) NOT NULL CONSTRAINT DF_shipment_freight DEFAULT 0 CHECK(freight_charge>=0), carrier_id INT NOT NULL REFERENCES dbo.carrier(id), origin_hub_id INT NOT NULL REFERENCES dbo.hub(id), destination_hub_id INT NOT NULL REFERENCES dbo.hub(id), CONSTRAINT CK_shipment_hubs CHECK(origin_hub_id<>destination_hub_id), CONSTRAINT CK_shipment_eta CHECK(eta>=created_at));
CREATE TABLE dbo.customer_order(id INT IDENTITY(1,1) PRIMARY KEY, order_date DATETIME2(0) NOT NULL CONSTRAINT DF_order_date DEFAULT SYSDATETIME(), weight_kg DECIMAL(8,2) NOT NULL CHECK(weight_kg>0), is_fragile BIT NOT NULL CONSTRAINT DF_order_fragile DEFAULT 0, address_id INT NOT NULL REFERENCES dbo.address(id));
CREATE TABLE dbo.shipment_order(order_id INT NOT NULL REFERENCES dbo.customer_order(id), shipment_id INT NOT NULL REFERENCES dbo.shipment(id), allocated_weight_kg DECIMAL(8,2) NOT NULL CHECK(allocated_weight_kg>0), assigned_at DATETIME2(0) NOT NULL CONSTRAINT DF_shipment_order_assigned DEFAULT SYSDATETIME(), CONSTRAINT PK_shipment_order PRIMARY KEY(order_id,shipment_id));
CREATE TABLE dbo.scan(id INT IDENTITY(1,1) PRIMARY KEY, shipment_id INT NOT NULL REFERENCES dbo.shipment(id), hub_id INT NOT NULL REFERENCES dbo.hub(id), event_type VARCHAR(25) NOT NULL CHECK(event_type IN ('ARRIVED','DEPARTED','OUT_FOR_DELIVERY','DELIVERED')), scan_time DATETIME2(0) NOT NULL CONSTRAINT DF_scan_time DEFAULT SYSDATETIME(), scanned_by INT NOT NULL REFERENCES dbo.[user](id));
CREATE TABLE dbo.exception_case(id INT IDENTITY(1,1) PRIMARY KEY, shipment_id INT NOT NULL REFERENCES dbo.shipment(id), exception_type VARCHAR(40) NOT NULL, reason VARCHAR(255) NOT NULL, [status] VARCHAR(10) NOT NULL CONSTRAINT DF_exception_status DEFAULT 'OPEN' CHECK([status] IN ('OPEN','RESOLVED')), opened_at DATETIME2(0) NOT NULL CONSTRAINT DF_exception_opened DEFAULT SYSDATETIME(), resolved_at DATETIME2(0) NULL, resolution_note VARCHAR(255) NULL, resolved_by INT NULL REFERENCES dbo.[user](id), CONSTRAINT CK_exception_resolution CHECK(([status]='OPEN' AND resolved_at IS NULL AND resolved_by IS NULL) OR ([status]='RESOLVED' AND resolved_at IS NOT NULL AND resolved_by IS NOT NULL)));
GO
CREATE INDEX IX_address_customer ON dbo.address(customer_id);
CREATE INDEX IX_order_address ON dbo.customer_order(address_id);
CREATE INDEX IX_shipment_eta_status ON dbo.shipment(eta,status);
CREATE INDEX IX_scan_shipment_time ON dbo.scan(shipment_id,scan_time);
CREATE INDEX IX_exception_status_type ON dbo.exception_case(status,exception_type);
GO


USE SupplyChainDB;

SELECT name
FROM sys.tables
ORDER BY name;