import os
import pyodbc
from flask import Flask, jsonify, render_template, request

app = Flask(__name__)

SQL_SERVER = os.getenv("SQL_SERVER", r"MYSERVER\SQLEXPRESS")
SQL_DB = os.getenv("SQL_DB", "EcommerceDB")
ODBC_DRIVER = os.getenv("ODBC_DRIVER", "ODBC Driver 18 for SQL Server")


def get_conn(autocommit: bool = False):
    conn_str = (
        f"DRIVER={{{ODBC_DRIVER}}};"
        f"SERVER={SQL_SERVER};"
        f"DATABASE={SQL_DB};"
        "Trusted_Connection=yes;"
        "TrustServerCertificate=yes;"
    )
    return pyodbc.connect(conn_str, autocommit=autocommit)


@app.get("/")
def index():
    return render_template("index.html")


@app.get("/health")
def health():
    try:
        with get_conn() as conn:
            cur = conn.cursor()
            cur.execute("SELECT DB_NAME()")
            db_name = cur.fetchone()[0]
        return jsonify({"status": "ok", "database": db_name})
    except Exception as exc:
        return jsonify({"status": "error", "detail": str(exc)}), 500


@app.get("/products")
def list_products():
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT product_id, product_name, unit_price, stock_qty
            FROM dbo.Products
            ORDER BY product_id
            """
        )
        items = [
            {
                "product_id": r.product_id,
                "product_name": r.product_name,
                "unit_price": float(r.unit_price),
                "stock_qty": int(r.stock_qty),
            }
            for r in cur.fetchall()
        ]
    return jsonify(items)


@app.get("/api/orders")
def list_orders():
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT TOP 20 order_id, user_id, status, total_amount, created_at
            FROM dbo.Orders
            ORDER BY order_id DESC
            """
        )
        rows = [
            {
                "order_id": r.order_id,
                "user_id": r.user_id,
                "status": r.status,
                "total_amount": float(r.total_amount),
                "created_at": str(r.created_at),
            }
            for r in cur.fetchall()
        ]
    return jsonify(rows)


@app.get("/api/audit-logs")
def list_audit_logs():
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT TOP 20 log_id, user_id, action_type, target_table, record_id, event_time, ip_address
            FROM dbo.Audit_Logs
            ORDER BY log_id DESC
            """
        )
        rows = [
            {
                "log_id": r.log_id,
                "user_id": r.user_id,
                "action_type": r.action_type,
                "target_table": r.target_table,
                "record_id": str(r.record_id),
                "event_time": str(r.event_time),
                "ip_address": r.ip_address,
            }
            for r in cur.fetchall()
        ]
    return jsonify(rows)


@app.post("/api/orders")
def create_order():
    payload = request.get_json(silent=True) or {}
    raw_user_id = payload.get("user_id", 2)
    try:
        user_id = int(raw_user_id)
    except (TypeError, ValueError):
        user_id = 2

    items = payload.get("items") or []
    card_last4 = "".join(ch for ch in str(payload.get("card_last4", "4242")) if ch.isdigit())[-4:] or "4242"
    masked_card = f"XXXX-XXXX-XXXX-{card_last4}"
    client_ip = (request.remote_addr or "127.0.0.1")[:45]

    if not items:
        return jsonify({"error": "Cart is empty"}), 400

    conn = get_conn(autocommit=False)
    cur = conn.cursor()
    try:
        total_amount = 0.0
        resolved_items = []

        for item in items:
            pid = int(item["product_id"])
            qty = int(item["qty"])
            if qty <= 0:
                continue

            cur.execute(
                "SELECT product_name, unit_price, stock_qty FROM dbo.Products WHERE product_id = ?",
                (pid,),
            )
            row = cur.fetchone()
            if not row:
                raise ValueError(f"Product {pid} not found")
            if int(row.stock_qty) < qty:
                raise ValueError(f"Insufficient stock for {row.product_name}")

            price = float(row.unit_price)
            total_amount += price * qty
            resolved_items.append((pid, qty, price))

        if not resolved_items:
            raise ValueError("No valid items in cart")

        cur.execute(
            """
            INSERT INTO dbo.Orders (user_id, status, total_amount)
            OUTPUT INSERTED.order_id
            VALUES (?, 'PAID_DEMO', ?)
            """,
            (user_id, total_amount),
        )
        order_id = int(cur.fetchone()[0])

        for pid, qty, price in resolved_items:
            cur.execute(
                """
                INSERT INTO dbo.Order_Items (order_id, product_id, quantity, unit_price)
                VALUES (?, ?, ?, ?)
                """,
                (order_id, pid, qty, price),
            )
            cur.execute(
                """
                UPDATE dbo.Products
                SET stock_qty = stock_qty - ?
                WHERE product_id = ?
                """,
                (qty, pid),
            )

        cur.execute(
            """
            INSERT INTO dbo.Payments (order_id, amount_paid, status, CreditCard_Number)
            VALUES (?, ?, 'COMPLETED', ?)
            """,
            (order_id, total_amount, masked_card),
        )

        cur.execute(
            """
            INSERT INTO dbo.Audit_Logs
                (user_id, action_type, target_table, record_id, event_time, ip_address)
            VALUES (?, 'ORDER_CHECKOUT', 'Orders', ?, GETDATE(), ?)
            """,
            (user_id, str(order_id), client_ip),
        )

        conn.commit()
        return jsonify({"order_id": order_id, "total_amount": round(total_amount, 2), "masked_card": masked_card}), 201
    except Exception as exc:
        conn.rollback()
        return jsonify({"error": str(exc)}), 400
    finally:
        conn.close()


@app.post("/audit-test")
def audit_test():
    payload = request.get_json(silent=True) or {}
    try:
        user_id = int(payload.get("user_id", 2))
    except (TypeError, ValueError):
        user_id = 2
    action_type = str(payload.get("action_type", "FLASK_API_CHECK"))[:50]
    target_table = str(payload.get("target_table", "Products"))[:50]
    record_id = str(payload.get("record_id", "1"))[:50]
    client_ip = (request.remote_addr or "127.0.0.1")[:45]

    with get_conn(autocommit=True) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO dbo.Audit_Logs
                (user_id, action_type, target_table, record_id, event_time, ip_address)
            VALUES (?, ?, ?, ?, GETDATE(), ?)
            """,
            (user_id, action_type, target_table, record_id, client_ip),
        )
    return jsonify({"status": "logged", "action_type": action_type}), 201


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5001, debug=False)
