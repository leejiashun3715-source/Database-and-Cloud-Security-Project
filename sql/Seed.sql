USE EcommerceDB;
GO

-- 1. Merchants
INSERT INTO dbo.Merchants (company_name, company_address, company_email)
VALUES
    (N'Kuala Lumpur Tech Hub', N'Jalan Bukit Bintang, Kuala Lumpur', 'ops@kltechhub.example'),
    (N'PJ Daily Essentials', N'SS2, Petaling Jaya, Selangor', 'support@pjdaily.example');
GO

-- 2. Products
INSERT INTO dbo.Products (merchant_id, product_name, unit_price, stock_qty)
VALUES
    (1, N'USB-C Docking Station', 189.00, 25),
    (1, N'Mechanical Keyboard', 299.00, 15),
    (2, N'Stainless Thermal Flask', 65.00, 40);
GO

-- 3. Users
INSERT INTO dbo.Users (user_name, home_address, phone_no, email, CreditCard_Number, password_hash, role)
VALUES
    (N'admin_demo', N'Cyberjaya, Selangor', '0123456789', 'admin@demo.example', '4111111111111111', 'hash_demo_admin_01', 'Admin'),
    (N'buyer_ali', N'Subang Jaya, Selangor', '0198765432', 'ali@demo.example', '5500000000000004', 'hash_demo_buyer_02', 'Customer');
GO

-- 4. Orders
DECLARE @BuyerId INT = (SELECT TOP 1 user_id FROM dbo.Users WHERE user_name = N'buyer_ali');
DECLARE @Prod1Id INT = (SELECT TOP 1 product_id FROM dbo.Products WHERE product_name = N'USB-C Docking Station');
DECLARE @Prod3Id INT = (SELECT TOP 1 product_id FROM dbo.Products WHERE product_name = N'Stainless Thermal Flask');

INSERT INTO dbo.Orders (user_id, order_date, total_amount, status)
VALUES (@BuyerId, GETDATE(), 254.00, 'Paid');

DECLARE @OrderId INT = SCOPE_IDENTITY();

-- 5. Order_Items
INSERT INTO dbo.Order_Items (order_id, product_id, quantity, unit_price)
VALUES
    (@OrderId, @Prod1Id, 1, 189.00),
    (@OrderId, @Prod3Id, 1, 65.00);

-- 6. Payments
INSERT INTO dbo.Payments (order_id, user_id, CreditCard_Number, amount_paid, payment_date, payment_status)
VALUES (@OrderId, @BuyerId, '5500000000000004', 254.00, GETDATE(), 'Completed');

-- 7. Audit_Logs
INSERT INTO dbo.Audit_Logs (user_id, action_type, target_table, record_id, event_time, ip_address)
VALUES (@BuyerId, 'SEED_INSERT', 'Orders', CAST(@OrderId AS VARCHAR(20)), GETDATE(), '127.0.0.1');
GO