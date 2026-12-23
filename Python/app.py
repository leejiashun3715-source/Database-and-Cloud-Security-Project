import os
import pyodbc
from flask import Flask, jsonify, request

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
                "stock_qty": r.stock_qty,
            }
            for r in cur.fetchall()
        ]
    return jsonify(items)


@app.post("/audit-test")
def audit_test():
    payload = request.get_json(silent=True) or {}
    user_id = int(payload.get("user_id", 2))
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
    app.run(host="127.0.0.1", port=5000, debug=False)
