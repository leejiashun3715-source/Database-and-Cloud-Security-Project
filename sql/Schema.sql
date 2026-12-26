

CREATE DATABASE EcommerceDB;
GO
USE EcommerceDB;
GO
 
CREATE TABLE Merchants (
    merchant_id INT IDENTITY(1,1) PRIMARY KEY,
    company_name NVARCHAR(150) NOT NULL,
    company_address NVARCHAR(255) NOT NULL,
    company_email VARCHAR(120) NOT NULL
);
 
CREATE TABLE Users (
    user_id INT IDENTITY(1,1) PRIMARY KEY,
    user_name NVARCHAR(100) NOT NULL,
    home_address NVARCHAR(255) NOT NULL,
    phone_no VARCHAR(20) NOT NULL,
    email VARCHAR(120) NOT NULL UNIQUE,
    CreditCard_Number VARCHAR(25) NULL,
    password_hash VARCHAR(255) NOT NULL,
    role VARCHAR(20) NOT NULL,
    merchant_id INT NULL,
    CONSTRAINT FK_Users_Merchants FOREIGN KEY (merchant_id) REFERENCES Merchants(merchant_id)
);
 
CREATE TABLE Products (
    product_id INT IDENTITY(1,1) PRIMARY KEY,
    merchant_id INT NOT NULL FOREIGN KEY REFERENCES Merchants(merchant_id),
    product_name NVARCHAR(150) NOT NULL,
    unit_price DECIMAL(10,2) NOT NULL,
    stock_qty INT NOT NULL CHECK (stock_qty >= 0)
);
 
CREATE TABLE Orders (
    order_id INT IDENTITY(1,1) PRIMARY KEY,
    user_id INT NOT NULL FOREIGN KEY REFERENCES Users(user_id),
    order_date DATETIME NOT NULL DEFAULT GETDATE(),
    total_amount DECIMAL(10,2) NOT NULL,
    status VARCHAR(30) NOT NULL
);
 
CREATE TABLE Order_Items (
    order_item_id INT IDENTITY(1,1) PRIMARY KEY,
    order_id INT NOT NULL FOREIGN KEY REFERENCES Orders(order_id),
    product_id INT NOT NULL FOREIGN KEY REFERENCES Products(product_id),
    quantity INT NOT NULL CHECK (quantity > 0),
    unit_price DECIMAL(10,2) NOT NULL
);
 
CREATE TABLE Payments (
    payment_id INT IDENTITY(1,1) PRIMARY KEY,
    order_id INT NOT NULL FOREIGN KEY REFERENCES Orders(order_id),
    user_id INT NOT NULL FOREIGN KEY REFERENCES Users(user_id),
    CreditCard_Number VARCHAR(25) NULL,
    amount_paid DECIMAL(10,2) NOT NULL,
    payment_date DATETIME NOT NULL DEFAULT GETDATE(),
    payment_status VARCHAR(30) NOT NULL
);
 
CREATE TABLE Audit_Logs (
    log_id INT IDENTITY(1,1) PRIMARY KEY,
    user_id INT NULL FOREIGN KEY REFERENCES Users(user_id),
    action_type VARCHAR(50) NOT NULL,
    target_table VARCHAR(50) NOT NULL,
    record_id VARCHAR(50) NULL,
    event_time DATETIME NOT NULL DEFAULT GETDATE(),
    ip_address VARCHAR(45) NULL
);
GO
 
