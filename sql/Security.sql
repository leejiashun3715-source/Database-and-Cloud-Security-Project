USE EcommerceDB;
GO

-- A. Dynamic Data Masking
ALTER TABLE dbo.Users
ALTER COLUMN CreditCard_Number ADD MASKED WITH 
(FUNCTION = 'partial(0,"XXXX-XXXX-XXXX-",4)');
GO

ALTER TABLE dbo.Payments
ALTER COLUMN CreditCard_Number ADD MASKED WITH 
(FUNCTION = 'partial(0,"XXXX-XXXX-XXXX-",4)');
GO

-- B. Establish RBAC roles 
IF DATABASE_PRINCIPAL_ID('role_app_reader') IS NULL
    CREATE ROLE role_app_reader;
GO

IF DATABASE_PRINCIPAL_ID('role_audit_writer') IS NULL
    CREATE ROLE role_audit_writer;
GO

-- Least-privilege authorization: Grant only SELECT access to business tables.
GRANT SELECT ON dbo.Merchants TO role_app_reader;
GRANT SELECT ON dbo.Products TO role_app_reader;
GRANT SELECT ON dbo.Orders TO role_app_reader;
GRANT SELECT ON dbo.Order_Items TO role_app_reader;
GRANT SELECT ON dbo.Users TO role_app_reader;
GRANT SELECT ON dbo.Payments TO role_app_reader;

-- The audit role only permits the insertion of Audit_Logs.
GRANT INSERT, SELECT ON dbo.Audit_Logs TO role_audit_writer;
GO

-- C. Create an independent test database user (contained/no login dependency; facilitates direct verification via `EXECUTE AS`)
IF DATABASE_PRINCIPAL_ID('app_reader_user') IS NULL
    CREATE USER app_reader_user WITHOUT LOGIN;
GO

ALTER ROLE role_app_reader ADD MEMBER app_reader_user;
GO
