import os
import datetime
import sqlite3
import smtplib
import io
import base64
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from flask import Flask, render_template, request, redirect, url_for, session, jsonify, send_file, g
from flask_session import Session
from werkzeug.security import generate_password_hash, check_password_hash
from io import BytesIO
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
import qrcode

app = Flask(__name__)
app.config["SESSION_PERMANENT"] = False
app.config["SESSION_TYPE"] = "filesystem"
app.config["DATABASE"] = "canteen.db"
Session(app)

# Default menu items
DEFAULT_MENU = [
    (1, "Samosa", 15, "🥟", "https://loremflickr.com/400/300/samosa?lock=1", "Snacks"),
    (2, "Vada Pav", 20, "🍔", "https://loremflickr.com/400/300/vadapav?lock=2", "Snacks"),
    (3, "Paneer Butter Masala", 120, "🧈", "https://loremflickr.com/400/300/paneerbuttermasala?lock=3", "North Indian"),
    (4, "Butter Naan", 30, "🫓", "https://loremflickr.com/400/300/butternaan?lock=4", "North Indian"),
    (5, "Masala Dosa", 50, "🍘", "https://loremflickr.com/400/300/masaladosa?lock=5", "South Indian"),
    (6, "Idli Sambar", 40, "🍲", "https://loremflickr.com/400/300/idli?lock=6", "South Indian"),
    (7, "Veg Burger", 80, "🍔", "https://loremflickr.com/400/300/veggieburger?lock=7", "International"),
    (8, "Pasta Arrabbiata", 110, "🍝", "https://loremflickr.com/400/300/pasta?lock=8", "International"),
    (9, "Masala Chai", 12, "🍵", "https://loremflickr.com/400/300/masalachai?lock=9", "Snacks"),
    (10, "Pav Bhaji", 45, "🍛", "https://loremflickr.com/400/300/pavbhaji?lock=10", "Snacks"),
    (11, "Bhel Puri", 30, "🥗", "https://loremflickr.com/400/300/bhelpuri?lock=11", "Snacks"),
    (12, "Dahi Puri", 35, "🥣", "https://loremflickr.com/400/300/dahipuri?lock=12", "Snacks"),
    (13, "French Fries", 50, "🍟", "https://loremflickr.com/400/300/frenchfries?lock=13", "Snacks"),
    (14, "Spring Rolls", 40, "🌯", "https://loremflickr.com/400/300/springrolls?lock=14", "Snacks"),
    (15, "Chole Bhature", 80, "🍲", "https://loremflickr.com/400/300/cholebhature?lock=15", "North Indian"),
    (16, "Dal Makhani", 100, "🍛", "https://loremflickr.com/400/300/dalmakhani?lock=16", "North Indian"),
    (17, "Aloo Paratha", 45, "🫓", "https://loremflickr.com/400/300/alooparatha?lock=17", "North Indian"),
    (18, "Rajma Chawal", 90, "🍚", "https://loremflickr.com/400/300/rajmachawal?lock=18", "North Indian"),
    (19, "Kadhai Paneer", 130, "🥘", "https://loremflickr.com/400/300/kadhaipaneer?lock=19", "North Indian"),
    (20, "Gulab Jamun (2 pcs)", 40, "🍮", "https://loremflickr.com/400/300/gulabjamun?lock=20", "North Indian"),
    (21, "Medu Vada", 35, "🍩", "https://loremflickr.com/400/300/meduvada?lock=21", "South Indian"),
    (22, "Uttapam", 55, "🥞", "https://loremflickr.com/400/300/uttapam?lock=22", "South Indian"),
    (23, "Pongal", 45, "🍚", "https://loremflickr.com/400/300/pongal?lock=23", "South Indian"),
    (24, "Rava Dosa", 55, "🍘", "https://loremflickr.com/400/300/ravadosa?lock=24", "South Indian"),
    (25, "Filter Coffee", 20, "☕", "https://loremflickr.com/400/300/filtercoffee?lock=25", "South Indian"),
    (26, "Lemon Rice", 50, "🍋", "https://loremflickr.com/400/300/lemonrice?lock=26", "South Indian"),
    (27, "Margherita Pizza", 150, "🍕", "https://loremflickr.com/400/300/pizza?lock=27", "International"),
    (28, "French Toast", 60, "🍞", "https://loremflickr.com/400/300/frenchtoast?lock=28", "International"),
    (29, "Club Sandwich", 90, "🥪", "https://loremflickr.com/400/300/sandwich?lock=29", "International"),
    (30, "Chocolate Shake", 70, "🥤", "https://loremflickr.com/400/300/chocolateshake?lock=30", "International"),
    (31, "Mango Smoothie", 75, "🥭", "https://loremflickr.com/400/300/mangosmoothie?lock=31", "International"),
    (32, "Caesar Salad", 95, "🥗", "https://loremflickr.com/400/300/salad?lock=32", "International"),
]

# Database helpers

def get_db():
    db = getattr(g, '_database', None)
    if db is None:
        db = g._database = sqlite3.connect(app.config['DATABASE'])
        db.row_factory = sqlite3.Row
    return db

@app.teardown_appcontext
def close_connection(exception):
    db = getattr(g, '_database', None)
    if db is not None:
        db.close()

def init_db():
    with app.app_context():
        db = get_db()
        db.executescript('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                role TEXT NOT NULL,
                role_id TEXT NOT NULL,
                email TEXT,
                password TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL,
                role TEXT NOT NULL,
                role_id TEXT NOT NULL,
                subtotal REAL NOT NULL,
                tax REAL NOT NULL,
                total REAL NOT NULL,
                payment_method TEXT NOT NULL,
                delivery_type TEXT DEFAULT 'Pickup',
                delivery_location TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS order_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_id INTEGER NOT NULL,
                item_name TEXT NOT NULL,
                item_price REAL NOT NULL,
                quantity INTEGER DEFAULT 1,
                FOREIGN KEY (order_id) REFERENCES orders (id)
            );
            CREATE TABLE IF NOT EXISTS menu_items (
                id INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                price REAL NOT NULL,
                icon TEXT,
                image TEXT,
                category TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS feedback (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_id INTEGER NOT NULL,
                username TEXT NOT NULL,
                rating INTEGER NOT NULL CHECK(rating >= 1 AND rating <= 5),
                comment TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (order_id) REFERENCES orders (id)
            );
        ''')
        db.commit()

def migrate_db():
    with app.app_context():
        db = get_db()
        columns = db.execute("PRAGMA table_info(orders)").fetchall()
        column_names = [col["name"] for col in columns]
        if "delivery_type" not in column_names:
            db.execute("ALTER TABLE orders ADD COLUMN delivery_type TEXT DEFAULT 'Pickup'")
        if "delivery_location" not in column_names:
            db.execute("ALTER TABLE orders ADD COLUMN delivery_location TEXT")
        # Migrate feedback table
        tables = db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='feedback'").fetchall()
        if not tables:
            db.execute('''
                CREATE TABLE feedback (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    order_id INTEGER NOT NULL,
                    username TEXT NOT NULL,
                    rating INTEGER NOT NULL CHECK(rating >= 1 AND rating <= 5),
                    comment TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (order_id) REFERENCES orders (id)
                )
            ''')
        db.commit()

def seed_data():
    with app.app_context():
        db = get_db()
        # Seed admin user
        admin = db.execute("SELECT * FROM users WHERE username = ?", ("Anand H",)).fetchone()
        hashed_password = generate_password_hash("Anand@1234")
        if not admin:
            db.execute(
                "INSERT INTO users (username, role, role_id, email, password) VALUES (?, ?, ?, ?, ?)",
                ("Anand H", "Admin", "ADMIN001", "admin@dsatm.edu", hashed_password)
            )
        else:
            # Ensure admin password is hashed (migration for existing plaintext passwords)
            db.execute(
                "UPDATE users SET password = ? WHERE username = ?",
                (hashed_password, "Anand H")
            )
        # Seed menu items
        count = db.execute("SELECT COUNT(*) as c FROM menu_items").fetchone()["c"]
        if count == 0:
            for item in DEFAULT_MENU:
                db.execute(
                    "INSERT INTO menu_items (id, name, price, icon, image, category) VALUES (?, ?, ?, ?, ?, ?)",
                    item
                )
        db.commit()

init_db()
seed_data()
migrate_db()

def get_menu():
    db = get_db()
    rows = db.execute("SELECT * FROM menu_items ORDER BY id").fetchall()
    menu = {}
    for row in rows:
        cat = row["category"]
        if cat not in menu:
            menu[cat] = []
        menu[cat].append({
            "id": row["id"],
            "name": row["name"],
            "price": row["price"],
            "icon": row["icon"] or "",
            "image": row["image"] or ""
        })
    return menu

def get_all_items():
    db = get_db()
    rows = db.execute("SELECT * FROM menu_items ORDER BY id").fetchall()
    return [dict(row) for row in rows]

def get_item_by_id(item_id):
    db = get_db()
    row = db.execute("SELECT * FROM menu_items WHERE id = ?", (int(item_id),)).fetchone()
    return dict(row) if row else None

def is_admin():
    return session.get("role") == "Admin"

def send_email_receipt(to_email, subject, html_body):
    try:
        smtp_server = os.getenv("SMTP_SERVER", "")
        smtp_port = int(os.getenv("SMTP_PORT", "587"))
        smtp_user = os.getenv("SMTP_USER", "")
        smtp_pass = os.getenv("SMTP_PASS", "")
        if not smtp_server or not smtp_user:
            return False, "SMTP not configured."
        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"] = smtp_user
        msg["To"] = to_email
        msg.attach(MIMEText(html_body, "html"))
        with smtplib.SMTP(smtp_server, smtp_port) as server:
            server.starttls()
            server.login(smtp_user, smtp_pass)
            server.sendmail(smtp_user, to_email, msg.as_string())
        return True, "Email sent!"
    except Exception as e:
        return False, str(e)

# Routes
@app.route("/", methods=["GET", "POST"])
@app.route("/login", methods=["GET", "POST"])
def login():
    error = None
    if request.method == "POST":
        mode = request.form.get("mode", "login")
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "").strip()
        db = get_db()

        if mode == "signin":
            role = request.form.get("role", "")
            role_id = request.form.get("role_id", "").strip()
            email = request.form.get("email", "").strip()
            if not role_id:
                error = "Please enter your ID (USN / Lecturer ID / Staff ID)."
            else:
                try:
                    hashed_pw = generate_password_hash(password)
                    db.execute(
                        "INSERT INTO users (username, role, role_id, email, password) VALUES (?, ?, ?, ?, ?)",
                        (username, role, role_id, email, hashed_pw)
                    )
                    db.commit()
                    session["user"] = username
                    session["role"] = role
                    session["role_id"] = role_id
                    session["email"] = email
                    session["cart"] = []
                    return redirect(url_for("home"))
                except sqlite3.IntegrityError:
                    error = "Username already exists. Please login."
        else:
            user = db.execute(
                "SELECT * FROM users WHERE username = ?",
                (username,)
            ).fetchone()
            if user and check_password_hash(user["password"], password):
                session["user"] = user["username"]
                session["role"] = user["role"]
                session["role_id"] = user["role_id"]
                session["email"] = user["email"] or ""
                session["cart"] = []
                return redirect(url_for("home"))
            else:
                error = "Invalid username or password."

    return render_template("login.html", error=error)

@app.route("/home")
def home():
    if "user" not in session:
        return redirect(url_for("login"))
    search = request.args.get("search", "").lower()
    menu = get_menu()
    menu_filtered = {}
    if search:
        for cat, items in menu.items():
            filtered = [i for i in items if search in i["name"].lower()]
            if filtered:
                menu_filtered[cat] = filtered
    else:
        menu_filtered = menu
    return render_template("home.html", menu=menu_filtered, user=session["user"],
                           role=session.get("role"), cart_count=len(session.get("cart", [])), search=search)

@app.route("/add_to_cart", methods=["POST"])
def add_to_cart():
    item_id = request.json.get("id")
    item = get_item_by_id(item_id)
    if item:
        session["cart"].append(item)
        session.modified = True
        return jsonify({"success": True, "count": len(session["cart"])})
    return jsonify({"success": False, "message": "Item not found"}), 400

@app.route("/update_cart_qty", methods=["POST"])
def update_cart_qty():
    item_id = int(request.json.get("id"))
    action = request.json.get("action")
    cart = session.get("cart", [])
    if action == "inc":
        item = get_item_by_id(item_id)
        if item:
            cart.append(item)
            session.modified = True
            return jsonify({"success": True})
        return jsonify({"success": False, "message": "Item not found"}), 400
    elif action == "dec":
        for i, cart_item in enumerate(cart):
            if cart_item["id"] == item_id:
                cart.pop(i)
                session.modified = True
                return jsonify({"success": True})
        return jsonify({"success": False, "message": "Item not in cart"}), 400
    return jsonify({"success": False, "message": "Invalid action"}), 400

@app.route("/remove_item_group", methods=["POST"])
def remove_item_group():
    item_id = int(request.json.get("id"))
    cart = session.get("cart", [])
    session["cart"] = [item for item in cart if item["id"] != item_id]
    session.modified = True
    return jsonify({"success": True})

@app.route("/cart")
def view_cart():
    if "user" not in session:
        return redirect(url_for("login"))
    cart = session.get("cart", [])
    grouped = {}
    for item in cart:
        key = item["id"]
        if key not in grouped:
            grouped[key] = {**item, "qty": 0}
        grouped[key]["qty"] += 1
    subtotal = sum(item["price"] for item in cart)
    tax = subtotal * 0.05
    total = subtotal + tax
    return render_template("cart.html", grouped=grouped.values(), subtotal=subtotal, tax=tax, total=total)

@app.route("/payment", methods=["GET", "POST"])
def payment():
    if "user" not in session or not session.get("cart"):
        return redirect(url_for("home"))
    cart = session.get("cart", [])
    subtotal = sum(item["price"] for item in cart)
    tax = subtotal * 0.05
    total = subtotal + tax
    qr_b64 = None
    if request.method == "POST":
        session["payment_method"] = request.form.get("payment_method", "Cash")
        if session.get("role") == "Lecturer":
            delivery_type = request.form.get("delivery_type", "Pickup")
            session["delivery_type"] = delivery_type
            if delivery_type == "Delivery":
                block = request.form.get("block", "").strip()
                room = request.form.get("room_number", "").strip()
                session["delivery_location"] = f"Block {block}, Room {room}" if block and room else ""
            else:
                session["delivery_location"] = ""
        else:
            session["delivery_type"] = "Pickup"
            session["delivery_location"] = ""
        return redirect(url_for("bill"))
    upi_url = f"upi://pay?pa=dsatm-canteen@upi&pn=DSATM%20Canteen&am={total:.2f}&cu=INR"
    qr = qrcode.make(upi_url)
    buf = io.BytesIO()
    qr.save(buf, format="PNG")
    qr_b64 = base64.b64encode(buf.getvalue()).decode()
    return render_template("payment.html", subtotal=subtotal, tax=tax, total=total, qr_b64=qr_b64, role=session.get("role"))

@app.route("/bill")
def bill():
    if "user" not in session or not session.get("cart"):
        return redirect(url_for("home"))
    cart = session.get("cart", [])
    subtotal = sum(item["price"] for item in cart)
    tax = subtotal * 0.05
    total = subtotal + tax
    payment_method = session.get("payment_method", "Cash")
    delivery_type = session.get("delivery_type", "Pickup")
    delivery_location = session.get("delivery_location", "")
    return render_template("bill.html", cart=cart, subtotal=subtotal, tax=tax, total=total,
                           user=session["user"], payment_method=payment_method, now=datetime.datetime.now(),
                           delivery_type=delivery_type, delivery_location=delivery_location)

@app.route("/send_receipt", methods=["POST"])
def send_receipt():
    if "user" not in session:
        return jsonify({"success": False, "message": "Not logged in"})
    email = request.json.get("email", session.get("email", ""))
    if not email:
        return jsonify({"success": False, "message": "No email provided"})
    cart = session.get("cart", [])
    subtotal = sum(item["price"] for item in cart)
    tax = subtotal * 0.05
    total = subtotal + tax
    payment_method = session.get("payment_method", "Cash")
    delivery_type = session.get("delivery_type", "Pickup")
    delivery_location = session.get("delivery_location", "")
    delivery_html = ""
    if delivery_type and delivery_type != "Pickup":
        delivery_html = f"<p>Delivery: {delivery_type}</p>"
        if delivery_location:
            delivery_html += f"<p>Location: {delivery_location}</p>"
    items_html = "".join(f"<li>{item['name']} - ₹{item['price']}</li>" for item in cart)
    html = f"""<html><body>
    <h2>DSATM Canteen - Receipt</h2>
    <p>Customer: {session.get('user')}</p>
    <p>Date: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
    <p>Payment: {payment_method}</p>
    {delivery_html}
    <ul>{items_html}</ul>
    <p><strong>Subtotal:</strong> ₹{subtotal:.2f}</p>
    <p><strong>Tax (5%):</strong> ₹{tax:.2f}</p>
    <p><strong>Grand Total:</strong> ₹{total:.2f}</p>
    </body></html>"""
    success, msg = send_email_receipt(email, "DSATM Canteen Receipt", html)
    return jsonify({"success": success, "message": msg})

@app.route("/download_bill")
def download_bill():
    if "user" not in session or not session.get("cart"):
        return redirect(url_for("home"))
    cart = session.get("cart", [])
    subtotal = sum(item["price"] for item in cart)
    tax = subtotal * 0.05
    total = subtotal + tax
    payment_method = session.get("payment_method", "Cash")
    user = session.get("user")
    role = session.get("role")
    role_id = session.get("role_id", "N/A")
    delivery_type = session.get("delivery_type", "Pickup")
    delivery_location = session.get("delivery_location", "")

    db = get_db()
    cursor = db.execute(
        "INSERT INTO orders (username, role, role_id, subtotal, tax, total, payment_method, delivery_type, delivery_location) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (user, role, role_id, subtotal, tax, total, payment_method, delivery_type, delivery_location)
    )
    order_id = cursor.lastrowid
    qty_map = {}
    for item in cart:
        name = item["name"]
        qty_map[name] = qty_map.get(name, {"price": item["price"], "qty": 0})
        qty_map[name]["qty"] += 1
    for name, data in qty_map.items():
        db.execute(
            "INSERT INTO order_items (order_id, item_name, item_price, quantity) VALUES (?, ?, ?, ?)",
            (order_id, name, data["price"], data["qty"])
        )
    db.commit()

    buffer = BytesIO()
    p = canvas.Canvas(buffer, pagesize=letter)
    p.setFont("Helvetica-Bold", 20)
    p.drawCentredString(letter[0]/2, 770, "DSATM COLLEGE CANTEEN")
    p.setFont("Helvetica-Bold", 14)
    p.drawCentredString(letter[0]/2, 750, "OFFICIAL BILL")
    p.setFont("Helvetica", 11)
    p.drawString(50, 725, f"Customer: {user} ({role})")
    p.drawString(50, 710, f"ID: {role_id}")
    p.drawString(50, 695, f"Date: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    p.drawString(50, 680, f"Payment Method: {payment_method}")
    p.drawString(50, 665, f"Order #: {order_id}")
    if delivery_type and delivery_type != "Pickup":
        p.drawString(50, 650, f"Delivery: {delivery_type}")
        if delivery_location:
            p.drawString(50, 635, f"Location: {delivery_location}")
        y = 615
    else:
        y = 635
    p.setFont("Helvetica-Bold", 11)
    p.drawString(50, y, "Item")
    p.drawString(320, y, "Qty")
    p.drawString(400, y, "Price")
    p.drawRightString(550, y, "Total")
    p.line(50, y - 5, letter[0] - 50, y - 5)
    y -= 20
    p.setFont("Helvetica", 11)
    for name, data in qty_map.items():
        line_total = data["price"] * data["qty"]
        p.drawString(50, y, name)
        p.drawString(320, y, str(data["qty"]))
        p.drawString(400, y, f"₹{data['price']:.2f}")
        p.drawRightString(550, y, f"₹{line_total:.2f}")
        y -= 15

    p.line(50, y, letter[0] - 50, y)
    y -= 20
    p.setFont("Helvetica-Bold", 12)
    p.drawString(350, y, "Subtotal:")
    p.drawRightString(550, y, f"₹{subtotal:.2f}")
    y -= 18
    p.drawString(350, y, "Tax (5%):")
    p.drawRightString(550, y, f"₹{tax:.2f}")
    y -= 18
    p.setFont("Helvetica-Bold", 14)
    p.drawString(350, y, "Grand Total:")
    p.drawRightString(550, y, f"₹{total:.2f}")
    y -= 25
    p.setFont("Helvetica", 10)
    p.drawCentredString(letter[0]/2, y, "Thank you for dining with DSATM Canteen!")

    p.showPage()
    p.save()
    buffer.seek(0)
    session["cart"] = []
    session.modified = True
    return send_file(buffer, as_attachment=True, download_name='DSATM_Canteen_Bill.pdf', mimetype='application/pdf')

@app.route("/orders")
def orders():
    if "user" not in session:
        return redirect(url_for("login"))
    db = get_db()
    all_orders = db.execute(
        "SELECT * FROM orders WHERE username = ? ORDER BY created_at DESC",
        (session["user"],)
    ).fetchall()
    order_data = []
    for order in all_orders:
        items = db.execute("SELECT * FROM order_items WHERE order_id = ?", (order["id"],)).fetchall()
        feedback = db.execute("SELECT * FROM feedback WHERE order_id = ?", (order["id"],)).fetchone()
        order_data.append({"order": order, "items": items, "feedback": feedback})
    return render_template("orders.html", order_data=order_data)

@app.route("/feedback/<int:order_id>", methods=["GET", "POST"])
def feedback(order_id):
    if "user" not in session:
        return redirect(url_for("login"))
    db = get_db()
    order = db.execute(
        "SELECT * FROM orders WHERE id = ? AND username = ?",
        (order_id, session["user"])
    ).fetchone()
    if not order:
        return redirect(url_for("orders"))
    existing = db.execute(
        "SELECT * FROM feedback WHERE order_id = ? AND username = ?",
        (order_id, session["user"])
    ).fetchone()
    if request.method == "POST":
        if existing:
            return redirect(url_for("orders"))
        rating = request.form.get("rating", "0")
        comment = request.form.get("comment", "").strip()
        try:
            rating_val = int(rating)
            if rating_val < 1 or rating_val > 5:
                raise ValueError
        except ValueError:
            return render_template("feedback.html", order=order, error="Please select a rating between 1 and 5.")
        db.execute(
            "INSERT INTO feedback (order_id, username, rating, comment) VALUES (?, ?, ?, ?)",
            (order_id, session["user"], rating_val, comment)
        )
        db.commit()
        return redirect(url_for("orders"))
    items = db.execute("SELECT * FROM order_items WHERE order_id = ?", (order_id,)).fetchall()
    return render_template("feedback.html", order=order, items=items, existing=existing, error=None)

@app.route("/admin/feedbacks")
def admin_feedbacks():
    if not is_admin():
        return redirect(url_for("home"))
    db = get_db()
    feedbacks = db.execute(
        """SELECT f.*, o.total, o.payment_method, o.created_at as order_date
           FROM feedback f
           JOIN orders o ON f.order_id = o.id
           ORDER BY f.created_at DESC"""
    ).fetchall()
    avg_rating = db.execute("SELECT COALESCE(AVG(rating), 0) as avg FROM feedback").fetchone()["avg"]
    total_feedback = db.execute("SELECT COUNT(*) as c FROM feedback").fetchone()["c"]
    total_users = db.execute("SELECT COUNT(*) as c FROM users").fetchone()["c"]
    total_orders = db.execute("SELECT COUNT(*) as c FROM orders").fetchone()["c"]
    revenue = db.execute("SELECT COALESCE(SUM(total), 0) as s FROM orders").fetchone()["s"]
    return render_template("admin.html", feedbacks=feedbacks, avg_rating=avg_rating,
                           total_feedback=total_feedback, total_users=total_users,
                           total_orders=total_orders, revenue=revenue, active_tab="feedbacks")

@app.route("/admin")
def admin_dashboard():
    if not is_admin():
        return redirect(url_for("home"))
    db = get_db()
    total_users = db.execute("SELECT COUNT(*) as c FROM users").fetchone()["c"]
    total_orders = db.execute("SELECT COUNT(*) as c FROM orders").fetchone()["c"]
    revenue = db.execute("SELECT COALESCE(SUM(total), 0) as s FROM orders").fetchone()["s"]
    total_feedback = db.execute("SELECT COUNT(*) as c FROM feedback").fetchone()["c"]
    avg_rating = db.execute("SELECT COALESCE(AVG(rating), 0) as avg FROM feedback").fetchone()["avg"]
    users = db.execute("SELECT * FROM users ORDER BY id DESC LIMIT 20").fetchall()
    orders_list = db.execute("SELECT * FROM orders ORDER BY created_at DESC LIMIT 20").fetchall()
    menu_items = get_all_items()
    categories = sorted(set(item["category"] for item in menu_items))
    return render_template("admin.html", total_users=total_users, total_orders=total_orders,
                           revenue=revenue, users=users, orders=orders_list, menu_items=menu_items,
                           categories=categories, total_feedback=total_feedback, avg_rating=avg_rating)

@app.route("/admin/menu/add", methods=["POST"])
def admin_menu_add():
    if not is_admin():
        return redirect(url_for("home"))
    name = request.form.get("name", "").strip()
    price = request.form.get("price", "0")
    category = request.form.get("category", "").strip()
    icon = request.form.get("icon", "").strip()
    image = request.form.get("image", "").strip()
    if not name or not category:
        return redirect(url_for("admin_dashboard"))
    try:
        price_val = float(price)
    except ValueError:
        price_val = 0
    db = get_db()
    max_id = db.execute("SELECT COALESCE(MAX(id), 0) as m FROM menu_items").fetchone()["m"]
    db.execute(
        "INSERT INTO menu_items (id, name, price, icon, image, category) VALUES (?, ?, ?, ?, ?, ?)",
        (max_id + 1, name, price_val, icon, image, category)
    )
    db.commit()
    return redirect(url_for("admin_dashboard"))

@app.route("/admin/menu/edit/<int:item_id>", methods=["POST"])
def admin_menu_edit(item_id):
    if not is_admin():
        return redirect(url_for("home"))
    name = request.form.get("name", "").strip()
    price = request.form.get("price", "0")
    category = request.form.get("category", "").strip()
    icon = request.form.get("icon", "").strip()
    image = request.form.get("image", "").strip()
    try:
        price_val = float(price)
    except ValueError:
        price_val = 0
    db = get_db()
    db.execute(
        "UPDATE menu_items SET name = ?, price = ?, icon = ?, image = ?, category = ? WHERE id = ?",
        (name, price_val, icon, image, category, item_id)
    )
    db.commit()
    return redirect(url_for("admin_dashboard"))

@app.route("/admin/menu/delete/<int:item_id>", methods=["POST"])
def admin_menu_delete(item_id):
    if not is_admin():
        return redirect(url_for("home"))
    db = get_db()
    db.execute("DELETE FROM menu_items WHERE id = ?", (item_id,))
    db.commit()
    return redirect(url_for("admin_dashboard"))

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

if __name__ == "__main__":
    app.run(debug=True)

