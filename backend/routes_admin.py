from flask import jsonify, request
from app import app, query, execute, error, auth_required, car_json, CAR_SQL


@app.get("/api/v1/admin/stats")
@auth_required("admin", "staff")
def admin_stats():
    totals = query("SELECT (SELECT COUNT(*) FROM users) AS users, (SELECT COUNT(*) FROM cars) AS cars, (SELECT COUNT(*) FROM bookings) AS bookings, (SELECT COUNT(*) FROM reviews) AS reviews")[0]
    by_status = query("SELECT status, COUNT(*) AS total FROM bookings GROUP BY status")
    by_showroom = query("SELECT s.name, COUNT(bk.id) AS total FROM showrooms s LEFT JOIN bookings bk ON bk.showroom_id = s.id GROUP BY s.id, s.name")
    by_category = query("SELECT cat.name, COUNT(c.id) AS total FROM categories cat LEFT JOIN cars c ON c.category_id = cat.id GROUP BY cat.id, cat.name")
    return jsonify({"totals": totals, "bookings_by_status": by_status, "bookings_by_showroom": by_showroom, "cars_by_category": by_category})


@app.patch("/api/v1/bookings/<int:booking_id>/status")
@auth_required("admin", "staff")
def update_booking_status(booking_id):
    status = (request.get_json(silent=True) or {}).get("status")
    if status not in ("pending", "confirmed", "completed", "cancelled"):
        return error("Invalid status", 400)
    if not query("SELECT id FROM bookings WHERE id = %s", [booking_id]):
        return error("Booking not found", 404)
    execute("UPDATE bookings SET status = %s WHERE id = %s", [status, booking_id])
    return jsonify({"id": booking_id, "status": status})


@app.post("/api/v1/cars")
@auth_required("admin")
def create_car():
    d = request.get_json(silent=True) or {}
    brand = query("SELECT id FROM brands WHERE name = %s", [d.get("brand", "")])
    category = query("SELECT id FROM categories WHERE name = %s", [d.get("category", "")])
    if not brand or not category or not d.get("model") or not d.get("price") or not d.get("year"):
        return error("brand, category, model, price and year are required", 400)
    car_id = execute("INSERT INTO cars (brand_id, category_id, model, price, year, image, engine, battery_capacity, horsepower, transmission) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)", [brand[0]["id"], category[0]["id"], d["model"], d["price"], d["year"], d.get("image"), d.get("engine"), d.get("batteryCapacity"), d.get("horsepower"), d.get("transmission")])
    return jsonify(car_json(query(CAR_SQL + " WHERE c.id = %s", [car_id])[0])), 201


@app.delete("/api/v1/cars/<int:car_id>")
@auth_required("admin")
def delete_car(car_id):
    if not query("SELECT id FROM cars WHERE id = %s", [car_id]):
        return error("Car not found", 404)
    execute("DELETE FROM cars WHERE id = %s", [car_id])
    return jsonify({"deleted": car_id})