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
 
-- 3. Users (admin, customer, two merchant logins)
INSERT INTO dbo.Users (user_name, home_address, phone_no, email, CreditCard_Number, password_hash, role, merchant_id)
VALUES
    (N'admin_demo', N'Cyberjaya, Selangor', '0123456789', 'admin@demo.example', '4111111111111111',
     'scrypt:32768:8:1$byLYR4LpCj0sGsv4$47e0fb9d7fe94737402e36cbc2e56f68009d2664ac3f1c788eb3a05671e39982df108fa173713a825a9b949f7bd56dd941cecbca3b96c3e45f5f290a24302666', 'Admin', NULL),
    (N'buyer_ali', N'Subang Jaya, Selangor', '0198765432', 'ali@demo.example', '5500000000000004',
     'scrypt:32768:8:1$xFXZNJedzgxNmaF5$8d6f35b7adc8ae3b3e91553af77827f7a12cb8bbdbde30919a2a76ce2c668480585343866e878a96979a7f5c39c51a58e623b47ac658592bb6aafdd9b60fcc69', 'Customer', NULL),
    (N'Kuala Lumpur Tech Hub', N'Jalan Bukit Bintang, Kuala Lumpur', '0300000001', 'merchant1@demo.example', NULL,
     'scrypt:32768:8:1$Y1iYX2tjWiIwXaeP$bd8ca4a7bf86f3d29ec25d9cc879c2bc86e7015325268d4382eebeaa5aa2dca203c538b72843f626b3aa77a716be27ce685706ffc6fe68651ec443b6a79f7c67', 'Merchant', 1),
    (N'PJ Daily Essentials', N'SS2, Petaling Jaya, Selangor', '0300000002', 'merchant2@demo.example', NULL,
     'scrypt:32768:8:1$Xh8gXcxKXh5KRg7i$8a196badc549e64b7b139632e7de98012b72cbb2ed0eb07057d3845e14d29240059964d34aae5694f026f071eb8890d1713615e5f9f3220d939669cc67fe4427', 'Merchant', 2);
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
 
