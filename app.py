import os
import json
import base64
import sqlite3
import time
from functools import wraps
from flask import Flask, render_template, request, redirect, session, jsonify, g
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "smart_interior_secret_fallback_123")

# ---------------- PATHS ----------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_NAME = os.path.join(BASE_DIR, "database.db")
SAVE_DIR = os.path.join(BASE_DIR, "static", "saved_designs")
os.makedirs(SAVE_DIR, exist_ok=True)

# ---------------- HELPERS ----------------
def safe(text):
    return str(text).replace(" ", "_")


def login_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if "user" not in session:
            return redirect("/")
        return f(*args, **kwargs)
    return wrapper

# ---------------- DATABASE ----------------
def get_db():
    db = getattr(g, "_database", None)
    if db is None:
        db = g._database = sqlite3.connect(DB_NAME)
        db.row_factory = sqlite3.Row
    return db


@app.teardown_appcontext
def close_connection(exception):
    db = getattr(g, "_database", None)
    if db is not None:
        db.close()


def init_db():
    with app.app_context():
        db = get_db()
        c = db.cursor()

        c.execute(
            """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            email TEXT UNIQUE,
            password TEXT
        )
        """
        )

        c.execute(
            """
        CREATE TABLE IF NOT EXISTS designs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user TEXT,
            room_type TEXT,
            image_name TEXT,
            cost REAL,
            furniture_json TEXT,
            room_width REAL,
            room_height REAL,
            wall_color TEXT,
            floor_color TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
        """
        )

        db.commit()


init_db()

# ---------------- ROUTES ----------------

# LOGIN
@app.route("/", methods=["GET", "POST"])
def login():
    error = None
    if request.method == "POST":
        email = request.form["email"]
        password = request.form["password"]

        db = get_db()
        user = db.execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()

        if user and check_password_hash(user["password"], password):
            session["user"] = user["name"]
            session["email"] = user["email"]
            return redirect("/dashboard")
        error = "Invalid email or password"

    return render_template("login.html", error=error)


# REGISTER
@app.route("/register", methods=["GET", "POST"])
def register():
    error = None
    if request.method == "POST":
        name = request.form["name"]
        email = request.form["email"]
        password = generate_password_hash(request.form["password"])

        try:
            db = get_db()
            db.execute(
                "INSERT INTO users(name,email,password) VALUES(?,?,?)",
                (name, email, password),
            )
            db.commit()
            return redirect("/")
        except sqlite3.IntegrityError:
            error = "Email already registered"

    return render_template("register.html", error=error)


# DASHBOARD
@app.route("/dashboard")
@login_required
def dashboard():
    user = session["user"]
    db = get_db()

    recent_activity = db.execute(
        """
        SELECT room_type, cost, created_at
        FROM designs
        WHERE user=?
        ORDER BY created_at DESC
        LIMIT 5
    """,
        (user,),
    ).fetchall()

    return render_template(
        "dashboard.html", user=user, recent_activity=recent_activity
    )


# PROFILE
@app.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    db = get_db()
    user = db.execute(
        "SELECT * FROM users WHERE email=?", (session["email"],)
    ).fetchone()

    message = None
    error = None

    if request.method == "POST":
        old_password = request.form["old_password"]
        new_password = request.form["new_password"]

        if check_password_hash(user["password"], old_password):
            hashed_new = generate_password_hash(new_password)
            db.execute(
                "UPDATE users SET password=? WHERE email=?",
                (hashed_new, session["email"]),
            )
            db.commit()
            message = "Password updated successfully!"
        else:
            error = "Current password is incorrect."

    user_info = {"name": user["name"], "email": user["email"]}
    return render_template(
        "profile.html", user_info=user_info, message=message, error=error
    )


# MY DESIGNS
@app.route("/my_designs")
@login_required
def my_designs():
    db = get_db()
    rows = db.execute(
        "SELECT * FROM designs WHERE user=? ORDER BY created_at DESC",
        (session["user"],),
    ).fetchall()

    parsed_designs = []
    for d in rows:
        try:
            furniture_list = (
                json.loads(d["furniture_json"]).get("furniture", [])
                if d["furniture_json"]
                else []
            )
        except Exception:
            furniture_list = []

        parsed_designs.append(
            (
                d["id"],
                d["room_type"],
                d["image_name"],
                d["cost"],
                d["furniture_json"],
                furniture_list,
            )
        )

    return render_template("my_designs.html", designs=parsed_designs)


# GRAND INVOICE
@app.route("/grand_invoice")
@login_required
def grand_invoice():

    db = get_db()

    rows = db.execute(
        "SELECT * FROM designs WHERE user=? ORDER BY created_at DESC",
        (session["user"],),
    ).fetchall()

    # Subtotal
    subtotal = sum(d["cost"] for d in rows)

    # GST 18%
    gst = round(subtotal * 0.18, 2)

    # Grand Total
    grand_total = subtotal + gst

    # Date
    date = time.strftime("%d %b %Y")

    # Automatic Invoice Number
    invoice_number = "INV-" + time.strftime("%Y%m%d%H%M%S")

    return render_template(
        "grand_invoice.html",
        customer=session["user"],
        date=date,
        designs=rows,
        subtotal=subtotal,
        gst=gst,
        grand_total=grand_total,
        invoice_number=invoice_number
    )


# CREATE DESIGN
@app.route("/create_design")
@login_required
def create_design():
    design_id = request.args.get("id")
    design_data = None

    if design_id:
        db = get_db()
        row = db.execute(
            """
            SELECT * FROM designs
            WHERE id=? AND user=?
        """,
            (design_id, session["user"]),
        ).fetchone()

        if row and row["furniture_json"]:
            try:
                design_data = json.loads(row["furniture_json"])
            except Exception:
                design_data = None

    return render_template(
        "create_design.html", user=session["user"], design_data=design_data
    )


# DELETE DESIGN
@app.route("/delete_design/<int:design_id>", methods=["POST"])
@login_required
def delete_design(design_id):
    db = get_db()
    design = db.execute(
        "SELECT * FROM designs WHERE id=? AND user=?",
        (design_id, session["user"]),
    ).fetchone()

    if not design:
        return jsonify({"success": False, "error": "Not found"}), 404

    if design["image_name"]:
        path = os.path.join(SAVE_DIR, design["image_name"])
        if os.path.exists(path):
            os.remove(path)

    db.execute("DELETE FROM designs WHERE id=?", (design_id,))
    db.commit()

    return jsonify({"success": True})


# SAVE DESIGN
@app.route("/save", methods=["POST"])
@login_required
def save_design():
    data = request.get_json()
    user = session["user"]

    room_type = data.get("roomType", "Unknown")
    cost = float(data.get("totalBudget", 0))

    furniture_json = json.dumps(data)

    image_data = data.get("image")
    image_name = None

    if image_data:
        try:
            encoded = image_data.split(",", 1
            )[1] if "," in image_data else image_data

            image_name = f"{safe(user)}_{safe(room_type)}_{int(time.time())}.png"
            image_path = os.path.join(SAVE_DIR, image_name)

            with open(image_path, "wb") as f:
                f.write(base64.b64decode(encoded))

        except Exception as e:
            return jsonify({"success": False, "error": str(e)}), 400

    db = get_db()
    db.execute(
        """
        INSERT INTO designs
        (user, room_type, image_name, cost, furniture_json,
         room_width, room_height, wall_color, floor_color)
        VALUES (?,?,?,?,?,?,?,?,?)
    """,
        (
            user,
            room_type,
            image_name,
            cost,
            furniture_json,
            data.get("roomWidth"),
            data.get("roomHeight"),
            data.get("wallColor"),
            data.get("floorColor"),
        ),
    )
    db.commit()

    return jsonify({"success": True})


# CHATBOT
@app.route("/chatbot", methods=["POST"])
@login_required
def chatbot():
    data = request.get_json()
    message = data.get("message", "").lower()
    
    response = "I'm here to help you with your interior design! Try asking for a mood like 'luxury', 'cozy', or 'minimalist'."
    suggestions = []

    if "luxury" in message:
        response = "For a luxury look, I recommend using deep colors like navy or emerald, and adding a sectional sofa with gold-accented tables."
        suggestions = ["Sectional Sofa", "Modern Dining Table"]
    elif "cozy" in message:
        response = "To create a cozy atmosphere, try warm colors like beige or terracotta, and add plenty of soft seating like a plush sofa and chairs."
        suggestions = ["Modern Sofa", "Modern Chair", "Chair"]
    elif "minimalist" in message:
        response = "Minimalism is all about simplicity. Stick to a neutral palette like white or light gray, and use functional pieces like a simple wooden table."
        suggestions = ["Wooden Table", "Modern Chair"]
    elif "add" in message:
        if "sofa" in message:
            response = "I've added a sofa to your list of recommended items!"
            suggestions = ["Modern Sofa"]
        elif "chair" in message:
            response = "I've added a chair to your list of recommended items!"
            suggestions = ["Modern Chair"]
        elif "table" in message:
            response = "I've added a table to your list of recommended items!"
            suggestions = ["Wooden Table"]

    return jsonify({"response": response, "suggestions": suggestions})


# LOGOUT
@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")


# ---------------- MAIN ----------------
if __name__ == "__main__":
    app.run(debug=True)
