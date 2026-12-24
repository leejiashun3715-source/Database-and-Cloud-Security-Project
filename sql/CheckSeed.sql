USE EcommerceDB;
GO

SELECT 'Users' AS tbl, COUNT(*) AS rows_cnt FROM dbo.Users
UNION ALL SELECT 'Merchants', COUNT(*) FROM dbo.Merchants
UNION ALL SELECT 'Products', COUNT(*) FROM dbo.Products
UNION ALL SELECT 'Orders', COUNT(*) FROM dbo.Orders
UNION ALL SELECT 'Order_Items', COUNT(*) FROM dbo.Order_Items
UNION ALL SELECT 'Payments', COUNT(*) FROM dbo.Payments
UNION ALL SELECT 'Audit_Logs', COUNT(*) FROM dbo.Audit_Logs;
