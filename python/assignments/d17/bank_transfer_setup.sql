USE Day17DB;
GO
IF OBJECT_ID('dbo.usp_Transfer','P') IS NOT NULL DROP PROCEDURE dbo.usp_Transfer;
IF OBJECT_ID('dbo.BankAccounts','U') IS NOT NULL DROP TABLE dbo.BankAccounts;
GO
CREATE TABLE BankAccounts(
 account_id INT PRIMARY KEY, holder_name VARCHAR(100),
 balance DECIMAL(12,2) CHECK(balance>=0)
);
INSERT INTO BankAccounts VALUES(1,'Asha',5000),(2,'Bala',3000);
GO
CREATE PROCEDURE usp_Transfer
 @from_account INT, @to_account INT, @amount DECIMAL(12,2),
 @status INT OUTPUT
AS
BEGIN
 SET NOCOUNT ON;
 BEGIN TRY
  BEGIN TRANSACTION;
  UPDATE BankAccounts SET balance=balance-@amount
   WHERE account_id=@from_account AND balance>=@amount;
  IF @@ROWCOUNT=0 THROW 50002,'Insufficient balance/source missing',1;
  UPDATE BankAccounts SET balance=balance+@amount WHERE account_id=@to_account;
  IF @@ROWCOUNT=0 THROW 50003,'Destination account missing',1;
  COMMIT;
  SET @status=0;
 END TRY
 BEGIN CATCH
  IF @@TRANCOUNT>0 ROLLBACK;
  SET @status=ERROR_NUMBER();
 END CATCH
END;
GO
