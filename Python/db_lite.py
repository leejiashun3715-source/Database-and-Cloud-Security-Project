import os
import sqlite3
from werkzeug.security import generate_password_hash

DB_PATH = os.path.join(os.path.dirname(__file__), "ecommerce_local.db")


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db():
    conn = get_conn()
    cur = conn.cursor()

    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS Users (
            user_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_name TEXT NOT NULL,
            home_address TEXT NOT NULL,
            phone_no TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            CreditCard_Number TEXT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL,
            merchant_id INTEGER NULL
        );

        CREATE TABLE IF NOT EXISTS Merchants (
            merchant_id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_name TEXT NOT NULL,
            company_address TEXT NOT NULL,
            company_email TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS Products (
            product_id INTEGER PRIMARY KEY AUTOINCREMENT,
            merchant_id INTEGER NOT NULL REFERENCES Merchants(merchant_id),
            product_name TEXT NOT NULL,
            unit_price REAL NOT NULL,
            stock_qty INTEGER NOT NULL CHECK (stock_qty >= 0)
        );

        CREATE TABLE IF NOT EXISTS Orders (
            order_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL REFERENCES Users(user_id),
            order_date TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
            total_amount REAL NOT NULL,
            status TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS Order_Items (
            order_item_id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id INTEGER NOT NULL REFERENCES Orders(order_id),
            product_id INTEGER NOT NULL REFERENCES Products(product_id),
            quantity INTEGER NOT NULL CHECK (quantity > 0),
            unit_price REAL NOT NULL
        );

        CREATE TABLE IF NOT EXISTS Payments (
            payment_id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id INTEGER NOT NULL REFERENCES Orders(order_id),
            user_id INTEGER NOT NULL REFERENCES Users(user_id),
            CreditCard_Number TEXT NULL,
            amount_paid REAL NOT NULL,
            payment_date TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
            payment_status TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS Audit_Logs (
            log_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NULL REFERENCES Users(user_id),
            action_type TEXT NOT NULL,
            target_table TEXT NOT NULL,
            record_id TEXT NULL,
            event_time TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
            ip_address TEXT NULL
        );
        """
    )

    # 仅在空库时灌入 seed 数据（对齐你的 seed.sql）
    existing_merchants = cur.execute("SELECT COUNT(*) FROM Merchants").fetchone()[0]
    if existing_merchants == 0:
        cur.executemany(
            "INSERT INTO Merchants (company_name, company_address, company_email) VALUES (?, ?, ?)",
            [
                ("Kuala Lumpur Tech Hub", "Jalan Bukit Bintang, Kuala Lumpur", "ops@kltechhub.example"),
                ("PJ Daily Essentials", "SS2, Petaling Jaya, Selangor", "support@pjdaily.example"),
            ],
        )

        cur.executemany(
            "INSERT INTO Products (merchant_id, product_name, unit_price, stock_qty) VALUES (?, ?, ?, ?)",
            [
                (1, "USB-C Docking Station", 189.00, 25),
                (1, "Mechanical Keyboard", 299.00, 15),
                (2, "Stainless Thermal Flask", 65.00, 40),
            ],
        )

        # 预置 Admin、Customer 与两位 Merchant 测试账号（默认密码统一为 Demo@123，方便本地测试）
        demo_pw = generate_password_hash("Demo@123")
        cur.executemany(
            """
            INSERT INTO Users
                (user_name, home_address, phone_no, email, CreditCard_Number, password_hash, role, merchant_id)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                ("admin_demo", "Cyberjaya, Selangor", "0123456789", "admin@demo.example", "4111111111111111", demo_pw, "Admin", None),
                ("buyer_ali", "Subang Jaya, Selangor", "0198765432", "ali@demo.example", "5500000000000004", demo_pw, "Customer", None),
                ("merchant_kl", "Jalan Bukit Bintang, Kuala Lumpur", "0111111111", "merchant1@demo.example", None, demo_pw, "Merchant", 1),
                ("merchant_pj", "SS2, Petaling Jaya, Selangor", "0122222222", "merchant2@demo.example", None, demo_pw, "Merchant", 2),
            ],
        )

        buyer_id = cur.execute("SELECT user_id FROM Users WHERE email = ?", ("ali@demo.example",)).fetchone()[0]
        prod1_id = cur.execute("SELECT product_id FROM Products WHERE product_name = ?", ("USB-C Docking Station",)).fetchone()[0]
        prod3_id = cur.execute("SELECT product_id FROM Products WHERE product_name = ?", ("Stainless Thermal Flask",)).fetchone()[0]

        cur.execute(
            "INSERT INTO Orders (user_id, total_amount, status) VALUES (?, ?, ?)",
            (buyer_id, 254.00, "Paid"),
        )
        order_id = cur.lastrowid

        cur.executemany(
            "INSERT INTO Order_Items (order_id, product_id, quantity, unit_price) VALUES (?, ?, ?, ?)",
            [
                (order_id, prod1_id, 1, 189.00),
                (order_id, prod3_id, 1, 65.00),
            ],
        )

        cur.execute(
            "INSERT INTO Payments (order_id, user_id, CreditCard_Number, amount_paid, payment_status) VALUES (?, ?, ?, ?, ?)",
            (order_id, buyer_id, "5500000000000004", 254.00, "Completed"),
        )

        cur.execute(
            "INSERT INTO Audit_Logs (user_id, action_type, target_table, record_id, ip_address) VALUES (?, ?, ?, ?, ?)",
            (buyer_id, "SEED_INSERT", "Orders", str(order_id), "127.0.0.1"),
        )

    conn.commit()
    conn.close()


def log_audit(conn, user_id, action_type, target_table, record_id=None, ip_address="127.0.0.1"):
    conn.execute(
        """
        INSERT INTO Audit_Logs (user_id, action_type, target_table, record_id, ip_address)
        VALUES (?, ?, ?, ?, ?)
        """,
        (user_id, action_type, target_table, str(record_id) if record_id is not None else None, ip_address),
    )


def mask_card(card_number):
    if not card_number:
        return "-"
    digits = "".join(ch for ch in str(card_number) if ch.isdigit())
    last4 = digits[-4:] if len(digits) >= 4 else digits
    return f"XXXX-XXXX-XXXX-{last4}"