import os
import pyodbc

SQL_SERVER = os.environ.get("SQL_SERVER", r"MYSERVER\SQLEXPRESS")
SQL_DATABASE = os.environ.get("SQL_DATABASE", "EcommerceDB")
SQL_DRIVER = os.environ.get("SQL_DRIVER", "ODBC Driver 17 for SQL Server")
SQL_USER = os.environ.get("SQL_USER", "")
SQL_PASSWORD = os.environ.get("SQL_PASSWORD", "")


def get_conn():
    if SQL_USER and SQL_PASSWORD:
        conn_str = (
            f"DRIVER={{{SQL_DRIVER}}};"
            f"SERVER={SQL_SERVER};"
            f"DATABASE={SQL_DATABASE};"
            f"UID={SQL_USER};"
            f"PWD={SQL_PASSWORD};"
            "TrustServerCertificate=yes;"
        )
    else:
        conn_str = (
            f"DRIVER={{{SQL_DRIVER}}};"
            f"SERVER={SQL_SERVER};"
            f"DATABASE={SQL_DATABASE};"
            "Trusted_Connection=yes;"
            "TrustServerCertificate=yes;"
        )
    return pyodbc.connect(conn_str)


def rows_to_dicts(cursor):
    cols = [col[0] for col in cursor.description]
    return [dict(zip(cols, row)) for row in cursor.fetchall()]


def init_db():
    # VM 上已通过 Schema.sql / Seed.sql 初始化 EcommerceDB，这里保持空操作
    return


def log_audit(conn, user_id, action_type, target_table, record_id=None, ip_address="127.0.0.1"):
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO dbo.Audit_Logs (user_id, action_type, target_table, record_id, ip_address)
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
