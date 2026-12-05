from flask import jsonify, request, g
from app import app, query, execute, error, auth_required


@app.get("/api/v1/favorites")
@auth_required()
def list_favorites():
    rows = query("SELECT c.id, b.name AS brand, c.model, c.price, c.image FROM favorites f JOIN cars c ON c.id = f.car_id JOIN brands b ON b.id = c.brand_id WHERE f.user_id = %s ORDER BY f.created_at DESC", [g.user["id"]])
    for r in rows:
        r["price"] = float(r["price"])
    return jsonify(rows)


@app.post("/api/v1/favorites/<int:car_id>")
@auth_required()
def add_favorite(car_id):
    if not query("SELECT id FROM cars WHERE id = %s", [car_id]):
        return error("Car not found", 404)
    execute("INSERT IGNORE INTO favorites (user_id, car_id) VALUES (%s, %s)", [g.user["id"], car_id])
    return jsonify({"favorite": True}), 201


@app.delete("/api/v1/favorites/<int:car_id>")
@auth_required()
def remove_favorite(car_id):
    execute("DELETE FROM favorites WHERE user_id = %s AND car_id = %s", [g.user["id"], car_id])
    return jsonify({"favorite": False})


@app.get("/api/v1/cars/<int:car_id>/reviews")
def list_reviews(car_id):
    rows = query("SELECT r.id, u.full_name, r.rating, r.comment, r.created_at FROM reviews r JOIN users u ON u.id = r.user_id WHERE r.car_id = %s ORDER BY r.created_at DESC", [car_id])
    for r in rows:
        r["created_at"] = str(r["created_at"])
    avg = round(sum(r["rating"] for r in rows) / len(rows), 1) if rows else None
    return jsonify({"average": avg, "count": len(rows), "reviews": rows})


@app.post("/api/v1/cars/<int:car_id>/reviews")
@auth_required()
def add_review(car_id):
    d = request.get_json(silent=True) or {}
    rating = d.get("rating")
    if not isinstance(rating, int) or not 1 <= rating <= 5:
        return error("rating must be a whole number from 1 to 5", 400)
    if not query("SELECT id FROM cars WHERE id = %s", [car_id]):
        return error("Car not found", 404)
    review_id = execute("INSERT INTO reviews (user_id, car_id, rating, comment) VALUES (%s, %s, %s, %s)", [g.user["id"], car_id, rating, d.get("comment", "")])
    return jsonify({"id": review_id}), 201