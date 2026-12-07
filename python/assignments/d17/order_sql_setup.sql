-- Run in SQL Server Management Studio
IF DB_ID('Day17DB') IS NULL CREATE DATABASE Day17DB;
GO
USE Day17DB;
GO
IF OBJECT_ID('dbo.Orders','U') IS NOT NULL DROP TABLE dbo.Orders;
IF OBJECT_ID('dbo.Products','U') IS NOT NULL DROP TABLE dbo.Products;
GO
CREATE TABLE Products(product_name VARCHAR(100) PRIMARY KEY, stock INT NOT NULL);
INSERT INTO Products VALUES ('Pen',100),('Notebook',50),('Laptop',5);
CREATE TABLE Orders(
 order_id INT IDENTITY PRIMARY KEY, customer_name VARCHAR(100),
 product_name VARCHAR(100), quantity INT, amount DECIMAL(12,2),
 status VARCHAR(30), created_at DATETIME2 DEFAULT SYSDATETIME()
);
GO
CREATE OR ALTER PROCEDURE usp_PlaceOrder
 @customer_name VARCHAR(100), @product_name VARCHAR(100),
 @quantity INT, @amount DECIMAL(12,2)
AS
BEGIN
 SET NOCOUNT ON;
 BEGIN TRY
  BEGIN TRANSACTION;
  UPDATE Products SET stock=stock-@quantity
   WHERE product_name=@product_name AND stock>=@quantity;
  IF @@ROWCOUNT=0 THROW 50001,'Insufficient stock or product not found',1;
  INSERT INTO Orders(customer_name,product_name,quantity,amount,status)
   VALUES(@customer_name,@product_name,@quantity,@amount,'PLACED');
  COMMIT;
  SELECT 'SUCCESS' AS result;
 END TRY
 BEGIN CATCH
  IF @@TRANCOUNT>0 ROLLBACK;
  THROW;
 END CATCH
END;
GO
CREATE OR ALTER VIEW vw_order_summary AS
 SELECT order_id,customer_name,product_name,quantity,amount,status,created_at
 FROM Orders;
GO
