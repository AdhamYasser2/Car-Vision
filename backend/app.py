import os
from datetime import datetime, timedelta, timezone
from functools import wraps

import bcrypt
import jwt
import pymysql
from dotenv import load_dotenv
from flask import Flask, g, jsonify, request, send_from_directory
from flask_cors import CORS
from werkzeug.exceptions import HTTPException

load_dotenv()
app = Flask(__name__)
CORS(app)
JWT_SECRET = os.getenv("JWT_SECRET")

FRONTEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
FRONTEND_PAGES = {
    "index.html", "cars.html", "car-details.html",
    "test-drive.html", "signup.html", "admin.html",
}
FRONTEND_FOLDERS = ("css/", "js/", "images/")


def db():
    kwargs = {
        "host": os.getenv("DB_HOST"),
        "user": os.getenv("DB_USER"),
        "password": os.getenv("DB_PASSWORD", ""),
        "database": os.getenv("DB_NAME"),
        "cursorclass": pymysql.cursors.DictCursor,
        "autocommit": True,
    }
    port = os.getenv("DB_PORT")
    if port:
        kwargs["port"] = int(port)
    ca = os.getenv("DB_SSL_CA")
    if ca:
        kwargs["ssl_ca"] = ca
    if ca or os.getenv("DB_SSL") == "1":
        kwargs["ssl_verify_cert"] = True
        kwargs["ssl_verify_identity"] = True
    return pymysql.connect(**kwargs)


def query(sql, params=()):
    conn = db()
    try:
        with conn.cursor() as cur:
            cur.execute(sql, params)
            return cur.fetchall()
    finally:
        conn.close()


def execute(sql, params=()):
    conn = db()
    try:
        with conn.cursor() as cur:
            cur.execute(sql, params)
            return cur.lastrowid
    finally:
        conn.close()


def error(message, status):
    return jsonify({"error": message}), status


def auth_required(*roles):
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            header = request.headers.get("Authorization", "")
            if not header.startswith("Bearer "):
                return error("Missing token", 401)
            try:
                data = jwt.decode(header[7:], JWT_SECRET, algorithms=["HS256"])
            except jwt.PyJWTError:
                return error("Invalid or expired token", 401)
            if roles and data["role"] not in roles:
                return error("Forbidden", 403)
            g.user = {"id": int(data["sub"]), "role": data["role"]}
            return fn(*args, **kwargs)
        return wrapper
    return decorator


CAR_SQL = """
SELECT c.id, b.name AS brand, c.model, cat.name AS category, c.price, c.year,
       c.image, c.engine, c.battery_capacity, c.horsepower, c.transmission
FROM cars c
JOIN brands b ON b.id = c.brand_id
JOIN categories cat ON cat.id = c.category_id
"""


def car_json(r):
    return {
        "id": r["id"], "brand": r["brand"], "model": r["model"],
        "category": r["category"], "price": float(r["price"]),
        "year": r["year"], "image": r["image"], "engine": r["engine"],
        "batteryCapacity": r["battery_capacity"],
        "horsepower": r["horsepower"], "transmission": r["transmission"],
    }


@app.get("/api/health")
def health():
    return jsonify({"status": "ok"})


@app.get("/")
def home():
    return send_from_directory(FRONTEND_DIR, "index.html")


@app.get("/<path:filename>")
def frontend_file(filename):
    if filename in FRONTEND_PAGES or filename.startswith(FRONTEND_FOLDERS):
        return send_from_directory(FRONTEND_DIR, filename)
    return error("Not found", 404)


@app.get("/api/v1/cars")
def list_cars():
    search = request.args.get("search", "").strip()
    category = request.args.get("category", "all")
    try:
        page = max(int(request.args.get("page", 1)), 1)
        per_page = min(max(int(request.args.get("per_page", 9)), 1), 50)
    except ValueError:
        return error("page and per_page must be numbers", 400)
    where, params = [], []
    if search:
        where.append("(b.name LIKE %s OR c.model LIKE %s)")
        params += [f"%{search}%", f"%{search}%"]
    if category != "all":
        where.append("cat.name = %s")
        params.append(category)
    clause = " WHERE " + " AND ".join(where) if where else ""
    total = query("SELECT COUNT(*) AS n FROM cars c JOIN brands b ON b.id = c.brand_id JOIN categories cat ON cat.id = c.category_id" + clause, params)[0]["n"]
    rows = query(CAR_SQL + clause + " ORDER BY c.id LIMIT %s OFFSET %s", params + [per_page, (page - 1) * per_page])
    return jsonify({"data": [car_json(r) for r in rows], "page": page, "per_page": per_page, "total": total})


@app.get("/api/v1/cars/<int:car_id>")
def get_car(car_id):
    rows = query(CAR_SQL + " WHERE c.id = %s", [car_id])
    if not rows:
        return error("Car not found", 404)
    return jsonify(car_json(rows[0]))


@app.post("/api/v1/auth/register")
def register():
    d = request.get_json(silent=True) or {}
    name, email, password = d.get("full_name", "").strip(), d.get("email", "").strip().lower(), d.get("password", "")
    if not name or "@" not in email or len(password) < 8:
        return error("Name, valid email and password (8+ chars) are required", 400)
    if query("SELECT id FROM users WHERE email = %s", [email]):
        return error("Email already registered", 409)
    hashed = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()
    user_id = execute("INSERT INTO users (full_name, email, password_hash, role_id) VALUES (%s, %s, %s, (SELECT id FROM roles WHERE name = 'user'))", [name, email, hashed])
    return jsonify({"id": user_id, "email": email, "role": "user"}), 201


@app.post("/api/v1/auth/login")
def login():
    d = request.get_json(silent=True) or {}
    rows = query("SELECT u.id, u.full_name, u.password_hash, r.name AS role FROM users u JOIN roles r ON r.id = u.role_id WHERE u.email = %s", [d.get("email", "").strip().lower()])
    if not rows or not bcrypt.checkpw(d.get("password", "").encode(), rows[0]["password_hash"].encode()):
        return error("Invalid email or password", 401)
    u = rows[0]
    token = jwt.encode({"sub": str(u["id"]), "role": u["role"], "exp": datetime.now(timezone.utc) + timedelta(hours=2)}, JWT_SECRET, algorithm="HS256")
    return jsonify({"token": token, "user": {"id": u["id"], "full_name": u["full_name"], "role": u["role"]}})


@app.post("/api/v1/bookings")
@auth_required()
def create_booking():
    d = request.get_json(silent=True) or {}
    try:
        datetime.strptime(d.get("test_date", ""), "%Y-%m-%d")
    except ValueError:
        return error("test_date must be YYYY-MM-DD", 400)
    showroom = query("SELECT id FROM showrooms WHERE name = %s", [d.get("showroom", "")])
    if not showroom or not query("SELECT id FROM cars WHERE id = %s", [d.get("car_id")]) or not d.get("test_time") or not d.get("phone"):
        return error("Valid car_id, showroom, test_time and phone are required", 400)
    booking_id = execute("INSERT INTO bookings (user_id, car_id, showroom_id, test_date, test_time, phone, special_requests) VALUES (%s, %s, %s, %s, %s, %s, %s)", [g.user["id"], d["car_id"], showroom[0]["id"], d["test_date"], d["test_time"], d["phone"], d.get("special_requests", "")])
    return jsonify({"id": booking_id, "status": "pending"}), 201


@app.get("/api/v1/bookings")
@auth_required()
def list_bookings():
    sql = "SELECT bk.id, CONCAT(b.name, ' ', c.model) AS car, s.name AS showroom, bk.test_date, bk.test_time, bk.status FROM bookings bk JOIN cars c ON c.id = bk.car_id JOIN brands b ON b.id = c.brand_id JOIN showrooms s ON s.id = bk.showroom_id"
    params = []
    if g.user["role"] == "user":
        sql += " WHERE bk.user_id = %s"
        params.append(g.user["id"])
    rows = query(sql + " ORDER BY bk.test_date DESC", params)
    for r in rows:
        r["test_date"] = str(r["test_date"])
    return jsonify(rows)


@app.errorhandler(404)
def not_found(_):
    return error("Not found", 404)


@app.errorhandler(HTTPException)
def http_error(e):
    return error(e.name, e.code)


@app.errorhandler(Exception)
def server_error(e):
    app.logger.exception(e)
    return error("Internal server error", 500)


if __name__ == "__main__":
    app.run(port=5001)
