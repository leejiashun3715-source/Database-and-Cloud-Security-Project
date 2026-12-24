--本篇只是为了测试CRUD来给task2的，注意老师只是要insert->delete->insert，需要那一部分就自取
--Search Value(before)
USE EcommerceDB;
GO
SELECT product_id, merchant_id, product_name, unit_price, stock_qty
FROM dbo.Products
ORDER BY product_id DESC;

--INSERTION (First)
INSERT INTO dbo.Products (merchant_id, product_name, unit_price, stock_qty)
VALUES (1, N'CRUD_Verify_A', 49.00, 10);
SELECT TOP 4 product_id, merchant_id, product_name, unit_price, stock_qty
FROM dbo.Products
ORDER BY product_id DESC;

--DELETION (First)
DELETE FROM dbo.Products
WHERE product_name = N'CRUD_Verify_A';
SELECT TOP 4 product_id, merchant_id, product_name, unit_price, stock_qty
FROM dbo.Products
ORDER BY product_id DESC;

--INSERTION(Second)
INSERT INTO dbo.Products
    (merchant_id, product_name, unit_price, stock_qty)
VALUES
    (1, N'UGREEN Power Bank 20000mAh', 129.00, 20),
    (1, N'UGREEN USB-C Hub 6-in-1', 89.00, 15),
    (1, N'UGREEN 65W GaN Charger', 99.00, 25),
    (1, N'UGREEN USB-C Cable 100W', 29.00, 50),
    (1, N'UGREEN Wireless Mouse', 59.00, 30);
SELECT TOP 9 product_id, merchant_id, product_name, unit_price, stock_qty
FROM dbo.Products
ORDER BY product_id DESC;

--DELETION(Second)
DELETE FROM dbo.Products
WHERE product_name IN (
    N'UGREEN Power Bank 20000mAh',
    N'UGREEN USB-C Hub 6-in-1',
    N'UGREEN 65W GaN Charger',
    N'UGREEN Wireless Mouse');
SELECT TOP 4 product_id, merchant_id, product_name, unit_price, stock_qty
FROM dbo.Products
ORDER BY product_id DESC;
