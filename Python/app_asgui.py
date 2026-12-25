import os
from functools import wraps
import pyodbc
from flask import (
    Flask,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash

from db_sqlserver import get_conn, init_db, log_audit, mask_card, rows_to_dicts

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "dev-secret-change-before-vm")

init_db()


def get_client_ip():
    forwarded = request.headers.get("X-Forwarded-For", "")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.remote_addr or "127.0.0.1"


def login_required(role=None):
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            if "user_id" not in session:
                flash("Please log in first.", "warning")
                return redirect(url_for("index"))
            if role and session.get("role") != role:
                flash("Access denied for your role.", "danger")
                return redirect(url_for("index"))
            return fn(*args, **kwargs)

        return wrapper

    return decorator


def fetch_one_dict(cur, sql, params=()):
    cur.execute(sql, params)
    row = cur.fetchone()
    if row is None:
        return None
    cols = [col[0] for col in cur.description]
    return dict(zip(cols, row))


def get_scope_identity(cur):
    cur.execute("SELECT CAST(SCOPE_IDENTITY() AS INT)")
    val = cur.fetchone()[0]
    return int(val) if val is not None else None


@app.route("/")
def index():
    if "user_id" in session:
        if session.get("role") == "Merchant":
            return redirect(url_for("merchant_dashboard"))
        return redirect(url_for("customer_dashboard"))
    return render_template("index.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    role = request.args.get("role", request.form.get("role", "Customer"))
    if role not in ("Customer", "Merchant"):
        role = "Customer"

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        ip = get_client_ip()

        if not email or not password:
            flash("Email and password are required.", "danger")
            return render_template("register.html", role=role)

        pw_hash = generate_password_hash(password)
        conn = get_conn()
        cur = conn.cursor()
        try:
            if role == "Customer":
                user_name = request.form.get("user_name", "").strip()
                home_address = request.form.get("home_address", "").strip()
                phone_no = request.form.get("phone_no", "").strip()
                if not all([user_name, home_address, phone_no]):
                    flash("Please fill in name, address, and phone number.", "danger")
                    return render_template("register.html", role=role)

                cur.execute(
                    """
                    INSERT INTO dbo.Users
                        (user_name, home_address, phone_no, email, CreditCard_Number, password_hash, role, merchant_id)
                    VALUES (?, ?, ?, ?, NULL, ?, 'Customer', NULL)
                    """,
                    (user_name, home_address, phone_no, email, pw_hash),
                )
                new_user_id = get_scope_identity(cur)
                log_audit(conn, new_user_id, "REGISTER_CUSTOMER", "Users", new_user_id, ip)
                conn.commit()
                flash("Customer account created. You can log in now.", "success")
                return redirect(url_for("login", role="Customer"))

            # Merchant registration
            company_name = request.form.get("company_name", "").strip()
            company_address = request.form.get("company_address", "").strip()
            phone_no = request.form.get("phone_no", "").strip() or "0000000000"
            if not all([company_name, company_address]):
                flash("Company name and address are required.", "danger")
                return render_template("register.html", role=role)

            cur.execute(
                """
                INSERT INTO dbo.Merchants (company_name, company_address, company_email)
                VALUES (?, ?, ?)
                """,
                (company_name, company_address, email),
            )
            merchant_id = get_scope_identity(cur)

            cur.execute(
                """
                INSERT INTO dbo.Users
                    (user_name, home_address, phone_no, email, CreditCard_Number, password_hash, role, merchant_id)
                VALUES (?, ?, ?, ?, NULL, ?, 'Merchant', ?)
                """,
                (company_name, company_address, phone_no, email, pw_hash, merchant_id),
            )
            new_user_id = get_scope_identity(cur)
            log_audit(conn, new_user_id, "REGISTER_MERCHANT", "Merchants", merchant_id, ip)
            conn.commit()
            flash("Merchant account created. You can log in now.", "success")
            return redirect(url_for("login", role="Merchant"))

        except pyodbc.IntegrityError:
            conn.rollback()
            flash("This email is already registered.", "danger")
        finally:
            conn.close()

    return render_template("register.html", role=role)


@app.route("/login", methods=["GET", "POST"])
def login():
    role = request.args.get("role", request.form.get("role", "Customer"))
    if role not in ("Customer", "Merchant"):
        role = "Customer"

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        ip = get_client_ip()

        conn = get_conn()
        cur = conn.cursor()
        try:
            user = fetch_one_dict(
                cur,
                "SELECT * FROM dbo.Users WHERE email = ?",
                (email,),
            )

            if not user or not check_password_hash(user["password_hash"], password):
                log_audit(conn, None, "LOGIN_FAILED", "Users", email, ip)
                conn.commit()
                flash("Invalid email or password.", "danger")
                return render_template("login.html", role=role)

            if role == "Merchant" and user["role"] != "Merchant":
                flash("This account is not a Merchant account.", "danger")
                return render_template("login.html", role=role)

            if role == "Customer" and user["role"] not in ("Customer", "Admin"):
                flash("This account is not a Customer account.", "danger")
                return render_template("login.html", role=role)

            session.clear()
            session["user_id"] = user["user_id"]
            session["user_name"] = user["user_name"]
            session["role"] = user["role"]
            session["merchant_id"] = user["merchant_id"]

            log_audit(conn, user["user_id"], "LOGIN", "Users", user["user_id"], ip)
            conn.commit()

            if user["role"] == "Merchant":
                return redirect(url_for("merchant_dashboard"))
            return redirect(url_for("customer_dashboard"))
        finally:
            conn.close()

    return render_template("login.html", role=role)


@app.route("/logout")
def logout():
    user_id = session.get("user_id")
    if user_id:
        conn = get_conn()
        try:
            log_audit(conn, user_id, "LOGOUT", "Users", user_id, get_client_ip())
            conn.commit()
        finally:
            conn.close()
    session.clear()
    flash("Logged out.", "info")
    return redirect(url_for("index"))


@app.route("/customer")
@login_required()
def customer_dashboard():
    conn = get_conn()
    cur = conn.cursor()
    try:
        cur.execute(
            """
            SELECT p.product_id, p.product_name, p.unit_price, p.stock_qty, m.company_name
            FROM dbo.Products p
            JOIN dbo.Merchants m ON p.merchant_id = m.merchant_id
            ORDER BY p.product_id
            """
        )
        products = rows_to_dicts(cur)

        cur.execute(
            """
            SELECT o.order_id, o.order_date, o.total_amount, o.status, p.CreditCard_Number, p.payment_status
            FROM dbo.Orders o
            LEFT JOIN dbo.Payments p ON o.order_id = p.order_id
            WHERE o.user_id = ?
            ORDER BY o.order_id DESC
            """,
            (session["user_id"],),
        )
        orders = rows_to_dicts(cur)
    finally:
        conn.close()

    masked_orders = []
    for o in orders:
        row = dict(o)
        row["masked_card"] = mask_card(o["CreditCard_Number"])
        masked_orders.append(row)

    return render_template(
        "customer.html",
        products=products,
        orders=masked_orders,
        user_name=session.get("user_name"),
    )


@app.route("/checkout/<int:product_id>", methods=["GET", "POST"])
@login_required()
def checkout(product_id):
    conn = get_conn()
    cur = conn.cursor()
    try:
        product = fetch_one_dict(
            cur,
            """
            SELECT p.product_id, p.product_name, p.unit_price, p.stock_qty, m.company_name
            FROM dbo.Products p
            JOIN dbo.Merchants m ON p.merchant_id = m.merchant_id
            WHERE p.product_id = ?
            """,
            (product_id,),
        )

        if not product:
            flash("Product not found.", "danger")
            return redirect(url_for("customer_dashboard"))

        if request.method == "POST":
            try:
                qty = int(request.form.get("quantity", "1"))
            except ValueError:
                qty = 0
            card_number = "".join(ch for ch in request.form.get("card_number", "") if ch.isdigit())
            ip = get_client_ip()

            if qty <= 0:
                flash("Quantity must be at least 1.", "danger")
                return render_template("checkout.html", product=product)

            if len(card_number) < 12:
                flash("Please enter a valid simulated card number (at least 12 digits).", "danger")
                return render_template("checkout.html", product=product)

            try:
                cur.execute(
                    """
                    UPDATE dbo.Products
                    SET stock_qty = stock_qty - ?
                    WHERE product_id = ? AND stock_qty >= ?
                    """,
                    (qty, product_id, qty),
                )
                if cur.rowcount == 0:
                    conn.rollback()
                    flash("Insufficient stock for this purchase.", "danger")
                    return render_template("checkout.html", product=product)

                total_amount = round(float(product["unit_price"]) * qty, 2)

                cur.execute(
                    "INSERT INTO dbo.Orders (user_id, total_amount, status) VALUES (?, ?, 'Paid')",
                    (session["user_id"], total_amount),
                )
                order_id = get_scope_identity(cur)

                cur.execute(
                    """
                    INSERT INTO dbo.Order_Items (order_id, product_id, quantity, unit_price)
                    VALUES (?, ?, ?, ?)
                    """,
                    (order_id, product_id, qty, product["unit_price"]),
                )

                cur.execute(
                    """
                    INSERT INTO dbo.Payments (order_id, user_id, CreditCard_Number, amount_paid, payment_status)
                    VALUES (?, ?, ?, ?, 'Completed')
                    """,
                    (order_id, session["user_id"], card_number, total_amount),
                )

                cur.execute(
                    "UPDATE dbo.Users SET CreditCard_Number = ? WHERE user_id = ?",
                    (card_number, session["user_id"]),
                )

                log_audit(conn, session["user_id"], "CHECKOUT_PAYMENT", "Orders", order_id, ip)
                conn.commit()
                flash(f"Simulated payment successful! Order #{order_id} created.", "success")
                return redirect(url_for("customer_dashboard"))
            except Exception as exc:
                conn.rollback()
                flash(f"Checkout failed: {exc}", "danger")
    finally:
        conn.close()

    return render_template("checkout.html", product=product)


@app.route("/merchant")
@login_required(role="Merchant")
def merchant_dashboard():
    merchant_id = session.get("merchant_id")
    conn = get_conn()
    cur = conn.cursor()
    try:
        merchant = fetch_one_dict(
            cur,
            "SELECT * FROM dbo.Merchants WHERE merchant_id = ?",
            (merchant_id,),
        )

        cur.execute(
            """
            SELECT product_id, product_name, unit_price, stock_qty
            FROM dbo.Products
            WHERE merchant_id = ?
            ORDER BY product_id
            """,
            (merchant_id,),
        )
        products = rows_to_dicts(cur)
    finally:
        conn.close()

    return render_template("merchant.html", merchant=merchant, products=products)


@app.route("/merchant/stock", methods=["POST"])
@login_required(role="Merchant")
def merchant_update_stock():
    merchant_id = session.get("merchant_id")
    product_id = request.form.get("product_id", type=int)
    delta = request.form.get("delta", type=int)
    ip = get_client_ip()

    if not product_id or delta is None:
        flash("Invalid stock update request.", "danger")
        return redirect(url_for("merchant_dashboard"))

    conn = get_conn()
    cur = conn.cursor()
    try:
        cur.execute(
            """
            UPDATE dbo.Products
            SET stock_qty = stock_qty + ?
            WHERE product_id = ? AND merchant_id = ? AND (stock_qty + ?) >= 0
            """,
            (delta, product_id, merchant_id, delta),
        )
        if cur.rowcount == 0:
            conn.rollback()
            flash("Update rejected: product not owned by you or stock would be negative.", "danger")
            return redirect(url_for("merchant_dashboard"))

        action = "STOCK_INCREASE" if delta >= 0 else "STOCK_DECREASE"
        log_audit(conn, session["user_id"], action, "Products", product_id, ip)
        conn.commit()
        flash("Stock updated.", "success")
    finally:
        conn.close()

    return redirect(url_for("merchant_dashboard"))


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
