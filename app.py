from flask import Flask, render_template, request, redirect, url_for, session, jsonify, flash
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
from pathlib import Path
from urllib.parse import quote

app = Flask(__name__)
app.secret_key = "grocery_shop_secret_key_2026"

BASE_DIR = Path(__file__).resolve().parent
DATABASE = BASE_DIR / "grocery.db"


# =========================================================
# DATABASE CONNECTION
# =========================================================
def get_db():
    conn = sqlite3.connect(str(DATABASE))
    conn.row_factory = sqlite3.Row
    return conn


def add_missing_column(conn, table, column, definition):
    """Safely add a column to an existing SQLite table if missing."""
    existing = {
        row["name"]
        for row in conn.execute(f"PRAGMA table_info({table})").fetchall()
    }
    if column not in existing:
        conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")


# =========================================================
# CREATE TABLES + MIGRATE EXISTING DATABASE
# =========================================================
def init_db():
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            phone TEXT NOT NULL DEFAULT '',
            password TEXT NOT NULL,
            role TEXT DEFAULT 'customer'
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            category TEXT NOT NULL,
            price REAL NOT NULL,
            stock INTEGER NOT NULL DEFAULT 0,
            unit TEXT DEFAULT 'pcs',
            expiry_date TEXT
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS cart (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            product_id INTEGER NOT NULL,
            quantity INTEGER NOT NULL DEFAULT 1,
            UNIQUE(user_id, product_id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            total REAL NOT NULL,
            payment_method TEXT NOT NULL,
            order_date TEXT NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS order_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id INTEGER NOT NULL,
            product_id INTEGER NOT NULL,
            product_name TEXT NOT NULL,
            price REAL NOT NULL,
            quantity INTEGER NOT NULL,
            subtotal REAL NOT NULL
        )
    """)

        # Migrate databases created by older versions
    add_missing_column(
        conn, "users", "phone", "TEXT NOT NULL DEFAULT ''"
    )
    add_missing_column(
        conn, "products", "image", "TEXT DEFAULT ''"
    )

    add_missing_column(conn, "orders", "full_name", "TEXT")
    add_missing_column(conn, "orders", "phone", "TEXT")
    add_missing_column(conn, "orders", "address", "TEXT")
    add_missing_column(conn, "orders", "city", "TEXT")
    add_missing_column(conn, "orders", "pincode", "TEXT")

    # Create the default admin account if it does not exist
    admin = cursor.execute(
        "SELECT id FROM users WHERE email = ?",
        ("admin@gmail.com",)
    ).fetchone()

    if not admin:
        cursor.execute("""
            INSERT INTO users (name, email, phone, password, role)
            VALUES (?, ?, ?, ?, ?)
        """, (
            "Admin",
            "admin@gmail.com",
            "9876543210",
            generate_password_hash("admin123"),
            "admin"
        ))

    # Add demo products only when the products table is empty
    product_count = cursor.execute(
        "SELECT COUNT(*) AS count FROM products"
    ).fetchone()["count"]

    if product_count == 0:
        demo_products = [
            ("Rice", "Grains", 60, 100, "kg", "2027-12-31"),
            ("Wheat", "Grains", 45, 100, "kg", "2027-12-31"),
            ("Sugar", "Grocery", 45, 80, "kg", "2027-10-30"),
            ("Salt", "Grocery", 25, 80, "kg", "2028-01-15"),
            ("Toor Dal", "Pulses", 130, 50, "kg", "2027-09-20"),
            ("Moong Dal", "Pulses", 120, 50, "kg", "2027-09-20"),
            ("Chana Dal", "Pulses", 90, 60, "kg", "2027-11-10"),
            ("Sunflower Oil", "Oil", 140, 50, "litre", "2027-06-15"),
            ("Tea", "Beverages", 180, 40, "pack", "2027-08-20"),
            ("Coffee", "Beverages", 250, 30, "pack", "2027-08-20"),
            ("Biscuits", "Snacks", 30, 100, "pack", "2027-04-15"),
            ("Bread", "Bakery", 40, 30, "pack", "2027-12-05"),
            ("Milk", "Dairy", 60, 50, "litre", "2027-10-03"),
            ("Butter", "Dairy", 55, 30, "pack", "2027-12-20"),
            ("Maggi", "Instant Food", 15, 100, "pack", "2027-05-10"),
            ("Tomato Ketchup", "Sauces", 120, 30, "bottle", "2027-07-15"),
            ("Soap", "Personal Care", 35, 100, "pcs", "2028-01-01"),
            ("Shampoo", "Personal Care", 120, 50, "bottle", "2028-01-01"),
            ("Toothpaste", "Personal Care", 95, 50, "pcs", "2028-01-01"),
            ("Detergent", "Cleaning", 110, 50, "pack", "2028-02-01")
        ]

        cursor.executemany("""
            INSERT INTO products
            (name, category, price, stock, unit, expiry_date)
            VALUES (?, ?, ?, ?, ?, ?)
        """, demo_products)

    # Assign image URLs to products that do not have images
    products_without_images = conn.execute("""
        SELECT id, name, category
        FROM products
        WHERE image IS NULL OR TRIM(image) = ''
    """).fetchall()

    for product in products_without_images:
        product_name = quote(
            product["name"].replace(" ", ",")
        )
        category = quote(
            product["category"].replace(" ", ",")
        )

        image_url = (
            f"https://loremflickr.com/400/300/"
            f"{product_name},{category},food"
        )

        conn.execute("""
            UPDATE products
            SET image = ?
            WHERE id = ?
        """, (image_url, product["id"]))

    conn.commit()
    conn.close()

# =========================================================
# HOME
# =========================================================
@app.route("/")
def home():
    if "user_id" in session:
        return redirect(url_for("products"))
    return render_template("index.html")


# =========================================================
# REGISTER
# =========================================================
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        phone = request.form.get("phone", "").strip()
        password = request.form.get("password", "")

        if not name or not email or not password:
            flash("Name, email and password are required.")
            return redirect(url_for("register"))

        conn = get_db()
        existing_user = conn.execute(
            "SELECT id FROM users WHERE email = ?", (email,)
        ).fetchone()

        if existing_user:
            conn.close()
            flash("Email already registered.")
            return redirect(url_for("register"))

        conn.execute("""
            INSERT INTO users (name, email, phone, password, role)
            VALUES (?, ?, ?, ?, ?)
        """, (
            name, email, phone,
            generate_password_hash(password), "customer"
        ))
        conn.commit()
        conn.close()

        flash("Registration successful. Please login.")
        return redirect(url_for("login"))

    return render_template("register.html")


# =========================================================
# LOGIN
# =========================================================
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        conn = get_db()
        user = conn.execute(
            "SELECT * FROM users WHERE email = ?", (email,)
        ).fetchone()
        conn.close()

        if user and check_password_hash(user["password"], password):
            session["user_id"] = user["id"]
            session["user_name"] = user["name"]
            session["role"] = user["role"]

            if user["role"] == "admin":
                return redirect(url_for("admin"))
            return redirect(url_for("products"))

        flash("Invalid email or password.")

    return render_template("login.html")


# =========================================================
# LOGOUT
# =========================================================
@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


# =========================================================
# PRODUCTS
# =========================================================
@app.route("/products")
def products():
    if "user_id" not in session:
        return redirect(url_for("login"))

    conn = get_db()

    products_list = conn.execute("""
        SELECT *
        FROM products
        ORDER BY category COLLATE NOCASE ASC,
                 name COLLATE NOCASE ASC
    """).fetchall()

    conn.close()

    return render_template(
        "products.html",
        products=products_list
    )


# =========================================================
# ADD PRODUCT - AVAILABLE TO EVERY LOGGED-IN USER
# =========================================================
@app.route("/product/add", methods=["GET", "POST"])
def add_product():
    if "user_id" not in session:
        flash("Please login first.")
        return redirect(url_for("login"))

    if request.method == "GET":
        return render_template("add_product.html")

    name = request.form.get("name", "").strip()
    category = request.form.get("category", "").strip()
    unit = request.form.get("unit", "pcs").strip() or "pcs"
    expiry_date = request.form.get("expiry_date", "").strip() or None
    image = request.form.get("image", "").strip()

    try:
        price = float(request.form.get("price", "0"))
        stock = int(request.form.get("stock", "0"))

        if not name or not category:
            flash("Product name and category are required.")
            return redirect(url_for("add_product"))

        if price < 0 or stock < 0:
            flash("Price and stock cannot be negative.")
            return redirect(url_for("add_product"))

        conn = get_db()

        conn.execute("""
            INSERT INTO products
            (name, category, price, stock, unit, expiry_date, image)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            name, category, price, stock,
            unit, expiry_date, image
        ))

        conn.commit()
        conn.close()

        flash("Product added successfully!")
        return redirect(url_for("products"))

    except (ValueError, sqlite3.Error) as error:
        flash(f"Could not add product: {error}")
        return redirect(url_for("add_product"))


# =========================================================
# DELETE PRODUCT - ADMIN ONLY
# =========================================================
@app.route("/admin/product/delete/<int:product_id>", methods=["GET", "POST"])
def delete_product(product_id):
    if session.get("role") != "admin":
        flash("Admin access required.")
        return redirect(url_for("login"))

    conn = get_db()
    conn.execute("DELETE FROM products WHERE id = ?", (product_id,))
    conn.commit()
    conn.close()
    flash("Product deleted.")
    return redirect(url_for("admin"))


# =========================================================
# ADD TO CART
# =========================================================
@app.route("/cart/add/<int:product_id>", methods=["POST"])
def add_to_cart(product_id):
    if "user_id" not in session:
        return redirect(url_for("login"))

    try:
        quantity = int(request.form.get("quantity", "1"))
    except ValueError:
        flash("Enter a valid quantity.")
        return redirect(url_for("products"))

    if quantity < 1:
        flash("Quantity must be at least 1.")
        return redirect(url_for("products"))

    conn = get_db()
    product = conn.execute(
        "SELECT * FROM products WHERE id = ?", (product_id,)
    ).fetchone()

    if not product:
        conn.close()
        flash("Product not found.")
        return redirect(url_for("products"))

    if product["stock"] < quantity:
        conn.close()
        flash("Not enough stock available.")
        return redirect(url_for("products"))

    existing = conn.execute("""
        SELECT * FROM cart WHERE user_id = ? AND product_id = ?
    """, (session["user_id"], product_id)).fetchone()

    if existing:
        new_quantity = existing["quantity"] + quantity
        if new_quantity > product["stock"]:
            conn.close()
            flash("Stock limit exceeded.")
            return redirect(url_for("products"))

        conn.execute("""
            UPDATE cart SET quantity = ?
            WHERE user_id = ? AND product_id = ?
        """, (new_quantity, session["user_id"], product_id))
    else:
        conn.execute("""
            INSERT INTO cart (user_id, product_id, quantity)
            VALUES (?, ?, ?)
        """, (session["user_id"], product_id, quantity))

    conn.commit()
    conn.close()
    flash("Product added to cart.")
    return redirect(url_for("products"))


# =========================================================
# CART
# =========================================================
@app.route("/cart")
def cart():
    if "user_id" not in session:
        return redirect(url_for("login"))

    conn = get_db()
    cart_items = conn.execute("""
        SELECT cart.id, cart.quantity,
               products.id AS product_id, products.name,
               products.price, products.stock, products.unit,
               products.price * cart.quantity AS subtotal
        FROM cart
        JOIN products ON cart.product_id = products.id
        WHERE cart.user_id = ?
    """, (session["user_id"],)).fetchall()

    total = sum(item["subtotal"] for item in cart_items)
    conn.close()
    return render_template("cart.html", cart_items=cart_items, total=total)


# =========================================================
# UPDATE CART
# =========================================================
@app.route("/cart/update/<int:cart_id>", methods=["POST"])
def update_cart(cart_id):
    if "user_id" not in session:
        return redirect(url_for("login"))

    try:
        quantity = int(request.form.get("quantity", "1"))
    except ValueError:
        flash("Enter a valid quantity.")
        return redirect(url_for("cart"))

    conn = get_db()
    item = conn.execute("""
        SELECT cart.*, products.stock
        FROM cart
        JOIN products ON cart.product_id = products.id
        WHERE cart.id = ? AND cart.user_id = ?
    """, (cart_id, session["user_id"])).fetchone()

    if item:
        if quantity <= 0:
            conn.execute(
                "DELETE FROM cart WHERE id = ? AND user_id = ?",
                (cart_id, session["user_id"])
            )
        elif quantity <= item["stock"]:
            conn.execute("""
                UPDATE cart SET quantity = ?
                WHERE id = ? AND user_id = ?
            """, (quantity, cart_id, session["user_id"]))
        else:
            flash("Quantity exceeds available stock.")

    conn.commit()
    conn.close()
    return redirect(url_for("cart"))


# =========================================================
# REMOVE FROM CART
# =========================================================
@app.route("/cart/remove/<int:cart_id>", methods=["GET", "POST"])
def remove_from_cart(cart_id):
    if "user_id" not in session:
        return redirect(url_for("login"))

    conn = get_db()
    conn.execute(
        "DELETE FROM cart WHERE id = ? AND user_id = ?",
        (cart_id, session["user_id"])
    )
    conn.commit()
    conn.close()
    return redirect(url_for("cart"))


# =========================================================
# CHECKOUT WITH DELIVERY ADDRESS
# =========================================================
@app.route("/checkout", methods=["POST"])
def checkout():
    if "user_id" not in session:
        return redirect(url_for("login"))

    full_name = request.form.get("full_name", "").strip()
    phone = request.form.get("phone", "").strip()
    address = request.form.get("address", "").strip()
    city = request.form.get("city", "").strip()
    pincode = request.form.get("pincode", "").strip()

    if not all([full_name, phone, address, city, pincode]):
        flash("Please fill all delivery details.")
        return redirect(url_for("cart"))

    if not phone.isdigit() or len(phone) != 10:
        flash("Enter a valid 10-digit mobile number.")
        return redirect(url_for("cart"))

    if not pincode.isdigit() or len(pincode) != 6:
        flash("Enter a valid 6-digit PIN code.")
        return redirect(url_for("cart"))

    payment_method = request.form.get("payment_method", "")
    allowed_payment_methods = ["Cash", "UPI", "Debit Card", "Credit Card"]

    if payment_method not in allowed_payment_methods:
        flash("Please select a valid payment method.")
        return redirect(url_for("cart"))

    user_id = session["user_id"]
    conn = get_db()

    try:
        cart_items = conn.execute("""
            SELECT cart.product_id, cart.quantity,
                   products.name, products.price, products.stock
            FROM cart
            JOIN products ON cart.product_id = products.id
            WHERE cart.user_id = ?
        """, (user_id,)).fetchall()

        if not cart_items:
            flash("Your cart is empty.")
            return redirect(url_for("cart"))

        total = 0
        for item in cart_items:
            if item["quantity"] > item["stock"]:
                flash(f"Not enough stock for {item['name']}.")
                return redirect(url_for("cart"))
            total += item["price"] * item["quantity"]

        order_date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO orders
            (user_id, total, payment_method, order_date,
             full_name, phone, address, city, pincode)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            user_id, total, payment_method, order_date,
            full_name, phone, address, city, pincode
        ))
        order_id = cursor.lastrowid

        for item in cart_items:
            subtotal = item["price"] * item["quantity"]
            cursor.execute("""
                INSERT INTO order_items
                (order_id, product_id, product_name,
                 price, quantity, subtotal)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                order_id, item["product_id"], item["name"],
                item["price"], item["quantity"], subtotal
            ))

            cursor.execute("""
                UPDATE products SET stock = stock - ?
                WHERE id = ? AND stock >= ?
            """, (item["quantity"], item["product_id"], item["quantity"]))

            if cursor.rowcount != 1:
                conn.rollback()
                flash(f"Stock changed for {item['name']}. Please try again.")
                return redirect(url_for("cart"))

        cursor.execute("DELETE FROM cart WHERE user_id = ?", (user_id,))
        conn.commit()
        flash(f"Order #{order_id} placed successfully!")
        return redirect(url_for("orders"))

    except sqlite3.Error as error:
        conn.rollback()
        flash(f"Could not place order: {error}")
        return redirect(url_for("cart"))
    finally:
        conn.close()


# =========================================================
# CUSTOMER ORDERS
# =========================================================
@app.route("/orders")
def orders():
    if "user_id" not in session:
        return redirect(url_for("login"))

    conn = get_db()

    orders = conn.execute("""
        SELECT *
        FROM orders
        WHERE user_id = ?
        ORDER BY id DESC
    """, (session["user_id"],)).fetchall()

    order_items = {}

    for order in orders:
        items = conn.execute("""
            SELECT product_name, price, quantity, subtotal
            FROM order_items
            WHERE order_id = ?
        """, (order["id"],)).fetchall()

        order_items[order["id"]] = items

    conn.close()

    return render_template(
        "orders.html",
        orders=orders,
        order_items=order_items
    )


# =========================================================
# ADMIN DASHBOARD
# =========================================================
@app.route("/admin")
def admin():
    if session.get("role") != "admin":
        flash("Admin access required.")
        return redirect(url_for("login"))

    conn = get_db()
    products_list = conn.execute(
        "SELECT * FROM products ORDER BY id DESC"
    ).fetchall()
    total_products = conn.execute(
        "SELECT COUNT(*) AS total FROM products"
    ).fetchone()["total"]
    total_orders = conn.execute(
        "SELECT COUNT(*) AS total FROM orders"
    ).fetchone()["total"]
    total_sales = conn.execute(
        "SELECT COALESCE(SUM(total), 0) AS total FROM orders"
    ).fetchone()["total"]
    total_customers = conn.execute("""
        SELECT COUNT(*) AS total FROM users WHERE role = 'customer'
    """).fetchone()["total"]
    low_stock = conn.execute("""
        SELECT * FROM products WHERE stock <= 10 ORDER BY stock ASC
    """).fetchall()
    conn.close()

    return render_template(
        "admin.html",
        products=products_list,
        total_products=total_products,
        total_orders=total_orders,
        total_sales=total_sales,
        total_customers=total_customers,
        low_stock=low_stock
    )


# =========================================================
# ADMIN ORDERS API
# =========================================================
@app.route("/api/admin/orders")
def admin_orders():
    if session.get("role") != "admin":
        return jsonify({"success": False, "message": "Admin access required."}), 403

    conn = get_db()
    rows = conn.execute("""
        SELECT orders.id, users.name, users.email,
               orders.total, orders.payment_method, orders.order_date,
               orders.full_name, orders.phone, orders.address,
               orders.city, orders.pincode
        FROM orders
        JOIN users ON orders.user_id = users.id
        ORDER BY orders.id DESC
    """).fetchall()
    conn.close()
    return jsonify([dict(row) for row in rows])


# =========================================================
# LOW STOCK API
# =========================================================
@app.route("/api/low-stock")
def low_stock():
    conn = get_db()
    rows = conn.execute("""
        SELECT * FROM products
        WHERE stock <= 10
        ORDER BY stock ASC
    """).fetchall()
    conn.close()
    return jsonify([dict(row) for row in rows])


# =========================================================
# EXPIRY PRODUCTS API
# =========================================================
@app.route("/api/expiry")
def expiry_products():
    conn = get_db()
    rows = conn.execute("""
        SELECT * FROM products
        WHERE expiry_date IS NOT NULL AND expiry_date != ''
        ORDER BY expiry_date ASC
    """).fetchall()
    conn.close()
    return jsonify([dict(row) for row in rows])


# =========================================================
# DASHBOARD API
# =========================================================
@app.route("/api/dashboard")
def dashboard_api():
    if session.get("role") != "admin":
        return jsonify({"success": False, "message": "Admin access required."}), 403

    conn = get_db()
    stats = {
        "total_products": conn.execute(
            "SELECT COUNT(*) AS total FROM products"
        ).fetchone()["total"],
        "total_orders": conn.execute(
            "SELECT COUNT(*) AS total FROM orders"
        ).fetchone()["total"],
        "total_sales": conn.execute(
            "SELECT COALESCE(SUM(total), 0) AS total FROM orders"
        ).fetchone()["total"],
        "total_customers": conn.execute(
            "SELECT COUNT(*) AS total FROM users WHERE role = 'customer'"
        ).fetchone()["total"],
        "low_stock": conn.execute(
            "SELECT COUNT(*) AS total FROM products WHERE stock <= 10"
        ).fetchone()["total"]
    }
    conn.close()
    return jsonify(stats)


# =========================================================
# ERROR HANDLERS
# =========================================================
@app.errorhandler(404)
def page_not_found(error):
    return """
    <h1>404 - Page Not Found</h1>
    <p>The requested page does not exist.</p>
    """, 404


@app.errorhandler(500)
def server_error(error):
    return """
    <h1>500 - Internal Server Error</h1>
    <p>Something went wrong on the server. Check the VS Code terminal.</p>
    """, 500


# =========================================================
# START APPLICATION
# =========================================================
if __name__ == "__main__":
    init_db()
    print("=" * 55)
    print("     GROCERY SHOP MANAGEMENT SYSTEM")
    print("=" * 55)
    print("Server running at: http://127.0.0.1:5000")
    print("Admin Login: admin@gmail.com")
    print("Admin Password: admin123")
    print("=" * 55)
    app.run(host="127.0.0.1", port=5000, debug=True)
