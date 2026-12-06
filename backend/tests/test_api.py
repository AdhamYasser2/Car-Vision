"""API tests for the CarVision backend.

Every test goes through the real Flask test client, so it exercises the real
routes, the real auth decorator, and real SQL against the carvision_test
database (see conftest.py). Route paths, request bodies and response shapes
below are copied from app.py, routes_user.py and routes_admin.py.

Seed data used by the assertions (seed.sql):
    car 1 = Nissan Sunny, Sedan, 800000, 2026
    car 3 = BYD Atto 3, Electric, 1683400, "60.5 KWH"
    9 cars total, showrooms "Nasr City" / "New Cairo" / "6th of October" / "Alexandria"
"""

import pytest

SUNNY_ID = 1
ATTO_ID = 3
TOTAL_SEEDED_CARS = 9

BOOKING = {
    "car_id": SUNNY_ID,
    "showroom": "Nasr City",
    "test_date": "2027-01-15",
    "test_time": "10:30",
    "phone": "01000000000",
    "special_requests": "Please call before",
}


# --------------------------------------------------------------------------- #
# health and public car browsing
# --------------------------------------------------------------------------- #

def test_health(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.get_json() == {"status": "ok"}


def test_list_cars_returns_first_page_of_seed_data(client):
    response = client.get("/api/v1/cars")
    assert response.status_code == 200
    body = response.get_json()

    assert body["page"] == 1
    assert body["per_page"] == 9
    assert body["total"] == TOTAL_SEEDED_CARS
    assert len(body["data"]) == TOTAL_SEEDED_CARS

    sunny = body["data"][0]
    assert set(sunny) == {
        "id", "brand", "model", "category", "price", "year", "image",
        "engine", "batteryCapacity", "horsepower", "transmission",
    }
    assert sunny["id"] == SUNNY_ID
    assert sunny["brand"] == "Nissan"
    assert sunny["model"] == "Sunny"
    assert sunny["category"] == "Sedan"
    assert sunny["price"] == 800000.0
    assert isinstance(sunny["price"], float)
    assert sunny["year"] == 2026
    assert sunny["engine"] == "1500 CC"
    assert sunny["batteryCapacity"] is None
    assert sunny["horsepower"] == "108 HP"
    assert sunny["transmission"] == "Automatic"


def test_list_cars_paginates(client):
    response = client.get("/api/v1/cars?page=3&per_page=4")
    body = response.get_json()

    assert response.status_code == 200
    assert body["page"] == 3
    assert body["per_page"] == 4
    assert body["total"] == TOTAL_SEEDED_CARS
    assert len(body["data"]) == 1
    assert body["data"][0]["id"] == 9


def test_list_cars_clamps_page_and_per_page(client):
    big = client.get("/api/v1/cars?per_page=500").get_json()
    assert big["per_page"] == 50
    assert len(big["data"]) == TOTAL_SEEDED_CARS

    small = client.get("/api/v1/cars?per_page=0").get_json()
    assert small["per_page"] == 1
    assert len(small["data"]) == 1

    first = client.get("/api/v1/cars?page=0").get_json()
    assert first["page"] == 1
    assert first["data"][0]["id"] == SUNNY_ID


def test_list_cars_search_matches_brand_and_model(client):
    by_brand = client.get("/api/v1/cars?search=BYD").get_json()
    assert by_brand["total"] == 2
    assert {car["brand"] for car in by_brand["data"]} == {"BYD"}

    by_model = client.get("/api/v1/cars?search=Tucson").get_json()
    assert by_model["total"] == 1
    assert by_model["data"][0]["model"] == "Tucson"

    empty = client.get("/api/v1/cars?search=no-such-car").get_json()
    assert empty["total"] == 0
    assert empty["data"] == []


def test_list_cars_filters_by_category(client):
    electric = client.get("/api/v1/cars?category=Electric").get_json()
    assert electric["total"] == 2
    assert {car["model"] for car in electric["data"]} == {"Atto 3", "Song Plus"}

    sport = client.get("/api/v1/cars?category=Sport").get_json()
    assert sport["total"] == 1
    assert sport["data"][0]["model"] == "Empow"

    everything = client.get("/api/v1/cars?category=all").get_json()
    assert everything["total"] == TOTAL_SEEDED_CARS


def test_get_car_detail(client):
    response = client.get("/api/v1/cars/%d" % ATTO_ID)
    body = response.get_json()

    assert response.status_code == 200
    assert body["id"] == ATTO_ID
    assert body["brand"] == "BYD"
    assert body["model"] == "Atto 3"
    assert body["category"] == "Electric"
    assert body["price"] == 1683400.0
    assert body["batteryCapacity"] == "60.5 KWH"
    assert body["engine"] is None
    assert body["horsepower"] == "201 HP"
    assert body["image"] == "images/atto.png"


def test_get_car_detail_unknown_id_returns_404(client):
    response = client.get("/api/v1/cars/9999")
    assert response.status_code == 404
    assert response.get_json() == {"error": "Car not found"}


# --------------------------------------------------------------------------- #
# auth: register / login
# --------------------------------------------------------------------------- #

def test_register_creates_a_user(client):
    response = client.post(
        "/api/v1/auth/register",
        json={"full_name": "  Nour Hassan ", "email": "Nour@Example.COM", "password": "longenough1"},
    )
    body = response.get_json()

    assert response.status_code == 201
    assert isinstance(body["id"], int)
    assert body["email"] == "nour@example.com"  # stored lowercase
    assert body["role"] == "user"
    assert "password" not in body and "password_hash" not in body

    # the new account can log in straight away
    login = client.post(
        "/api/v1/auth/login",
        json={"email": "nour@example.com", "password": "longenough1"},
    )
    assert login.status_code == 200


@pytest.mark.parametrize(
    "payload",
    [
        {"email": "a@example.com", "password": "longenough1"},          # no name
        {"full_name": "A", "email": "not-an-email", "password": "longenough1"},
        {"full_name": "A", "email": "a@example.com", "password": "short"},  # 7 chars
        {},
    ],
)
def test_register_rejects_invalid_payload(client, payload):
    response = client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == 400
    assert "error" in response.get_json()


def test_register_rejects_duplicate_email(client):
    first = client.post(
        "/api/v1/auth/register",
        json={"full_name": "Nour", "email": "nour@example.com", "password": "longenough1"},
    )
    assert first.status_code == 201

    again = client.post(
        "/api/v1/auth/register",
        json={"full_name": "Nour Again", "email": "NOUR@example.com", "password": "longenough1"},
    )
    assert again.status_code == 409
    assert again.get_json() == {"error": "Email already registered"}


def test_login_returns_token_and_user(client, user_token):
    response = client.post(
        "/api/v1/auth/login",
        json={"email": "user@example.com", "password": "Passw0rd123"},
    )
    body = response.get_json()

    assert response.status_code == 200
    assert isinstance(body["token"], str)
    assert body["token"].count(".") == 2  # looks like a JWT
    assert set(body["user"]) == {"id", "full_name", "role"}
    assert body["user"]["full_name"] == "User One"
    assert body["user"]["role"] == "user"
    assert isinstance(body["user"]["id"], int)
    assert "password_hash" not in body["user"]


def test_login_rejects_wrong_password(client, user_token):
    response = client.post(
        "/api/v1/auth/login",
        json={"email": "user@example.com", "password": "wrong-password"},
    )
    assert response.status_code == 401
    assert response.get_json() == {"error": "Invalid email or password"}


def test_login_rejects_unknown_email(client, db):
    response = client.post(
        "/api/v1/auth/login",
        json={"email": "nobody@example.com", "password": "Passw0rd123"},
    )
    assert response.status_code == 401
    assert response.get_json() == {"error": "Invalid email or password"}


# --------------------------------------------------------------------------- #
# auth guard
# --------------------------------------------------------------------------- #

def test_protected_route_requires_a_token(client, db):
    response = client.get("/api/v1/bookings")
    assert response.status_code == 401
    assert response.get_json() == {"error": "Missing token"}


def test_protected_route_rejects_a_bad_token(client, db):
    response = client.get("/api/v1/bookings", headers={"Authorization": "Bearer not-a-jwt"})
    assert response.status_code == 401
    assert response.get_json() == {"error": "Invalid or expired token"}


def test_expired_token_is_rejected(client, db):
    from datetime import datetime, timedelta, timezone

    import jwt

    import app as app_module

    expired = jwt.encode(
        {
            "sub": "1",
            "role": "user",
            "exp": datetime.now(timezone.utc) - timedelta(minutes=1),
        },
        app_module.JWT_SECRET,
        algorithm="HS256",
    )
    response = client.get("/api/v1/bookings", headers={"Authorization": "Bearer " + expired})
    assert response.status_code == 401
    assert response.get_json() == {"error": "Invalid or expired token"}


def test_token_signed_with_another_secret_is_rejected(client, db):
    import jwt

    forged = jwt.encode({"sub": "1", "role": "admin"}, "some-other-secret", algorithm="HS256")
    response = client.get("/api/v1/admin/stats", headers={"Authorization": "Bearer " + forged})
    assert response.status_code == 401


# --------------------------------------------------------------------------- #
# test drive bookings
# --------------------------------------------------------------------------- #

def test_create_booking_then_list_it(client, user_token, auth):
    created = client.post("/api/v1/bookings", json=BOOKING, headers=auth(user_token))
    body = created.get_json()

    assert created.status_code == 201
    assert isinstance(body["id"], int)
    assert body["status"] == "pending"

    listed = client.get("/api/v1/bookings", headers=auth(user_token))
    rows = listed.get_json()

    assert listed.status_code == 200
    assert len(rows) == 1
    assert rows[0]["id"] == body["id"]
    assert rows[0]["car"] == "Nissan Sunny"
    assert rows[0]["showroom"] == "Nasr City"
    assert rows[0]["test_date"] == "2027-01-15"  # serialised as a string
    assert rows[0]["test_time"] == "10:30"
    assert rows[0]["status"] == "pending"


@pytest.mark.parametrize(
    "override",
    [
        {"test_date": "15-01-2027"},     # wrong date format
        {"test_date": "not a date"},
        {"showroom": "Nowhere"},         # showroom must exist by name
        {"car_id": 9999},                # car must exist
        {"test_time": ""},
        {"phone": ""},
    ],
)
def test_create_booking_validation(client, user_token, auth, override):
    payload = dict(BOOKING, **override)
    response = client.post("/api/v1/bookings", json=payload, headers=auth(user_token))
    assert response.status_code == 400
    assert "error" in response.get_json()


def test_booking_persists_phone_and_special_requests(client, user_token, auth):
    """GET /api/v1/bookings does not return phone or special_requests, so the
    stored values are checked directly through the app's own query() helper."""
    import app as app_module

    booking_id = client.post(
        "/api/v1/bookings", json=BOOKING, headers=auth(user_token)
    ).get_json()["id"]

    row = app_module.query(
        "SELECT phone, special_requests FROM bookings WHERE id = %s", [booking_id]
    )[0]
    assert row["phone"] == BOOKING["phone"]
    assert row["special_requests"] == BOOKING["special_requests"]


def test_create_booking_requires_login(client, db):
    response = client.post("/api/v1/bookings", json=BOOKING)
    assert response.status_code == 401


def test_bookings_are_scoped_to_the_logged_in_user(client, user_token, other_user_token, auth):
    client.post("/api/v1/bookings", json=BOOKING, headers=auth(user_token))

    mine = client.get("/api/v1/bookings", headers=auth(user_token)).get_json()
    theirs = client.get("/api/v1/bookings", headers=auth(other_user_token)).get_json()

    assert len(mine) == 1
    assert theirs == []


def test_admin_sees_every_booking(client, user_token, other_user_token, admin_token, staff_token, auth):
    client.post("/api/v1/bookings", json=BOOKING, headers=auth(user_token))
    client.post("/api/v1/bookings", json=BOOKING, headers=auth(other_user_token))

    as_admin = client.get("/api/v1/bookings", headers=auth(admin_token)).get_json()
    assert len(as_admin) == 2

    as_staff = client.get("/api/v1/bookings", headers=auth(staff_token)).get_json()
    assert len(as_staff) == 2


# --------------------------------------------------------------------------- #
# favorites
# --------------------------------------------------------------------------- #

def test_favorites_round_trip(client, user_token, auth):
    added = client.post("/api/v1/favorites/%d" % SUNNY_ID, headers=auth(user_token))
    assert added.status_code == 201
    assert added.get_json() == {"favorite": True}

    listed = client.get("/api/v1/favorites", headers=auth(user_token))
    rows = listed.get_json()

    assert listed.status_code == 200
    assert len(rows) == 1
    assert rows[0]["id"] == SUNNY_ID
    assert rows[0]["brand"] == "Nissan"
    assert rows[0]["model"] == "Sunny"
    assert rows[0]["price"] == 800000.0
    assert rows[0]["image"] == "images/sunny.png"

    # adding the same car twice must not create a second row (INSERT IGNORE)
    client.post("/api/v1/favorites/%d" % SUNNY_ID, headers=auth(user_token))
    assert len(client.get("/api/v1/favorites", headers=auth(user_token)).get_json()) == 1

    removed = client.delete("/api/v1/favorites/%d" % SUNNY_ID, headers=auth(user_token))
    assert removed.status_code == 200
    assert removed.get_json() == {"favorite": False}
    assert client.get("/api/v1/favorites", headers=auth(user_token)).get_json() == []


def test_favorite_unknown_car_returns_404(client, user_token, auth):
    response = client.post("/api/v1/favorites/9999", headers=auth(user_token))
    assert response.status_code == 404
    assert response.get_json() == {"error": "Car not found"}


def test_favorites_require_login(client, db):
    assert client.get("/api/v1/favorites").status_code == 401
    assert client.post("/api/v1/favorites/%d" % SUNNY_ID).status_code == 401


# --------------------------------------------------------------------------- #
# reviews
# --------------------------------------------------------------------------- #

def test_reviews_create_and_list(client, user_token, auth):
    created = client.post(
        "/api/v1/cars/%d/reviews" % SUNNY_ID,
        json={"rating": 5, "comment": "Smooth ride"},
        headers=auth(user_token),
    )
    assert created.status_code == 201
    assert isinstance(created.get_json()["id"], int)

    response = client.get("/api/v1/cars/%d/reviews" % SUNNY_ID)
    body = response.get_json()

    assert response.status_code == 200
    assert body["count"] == 1
    assert body["average"] == 5.0
    assert body["reviews"][0]["full_name"] == "User One"
    assert body["reviews"][0]["rating"] == 5
    assert body["reviews"][0]["comment"] == "Smooth ride"
    assert isinstance(body["reviews"][0]["created_at"], str)


def test_reviews_average_across_users(client, user_token, other_user_token, auth):
    client.post("/api/v1/cars/%d/reviews" % SUNNY_ID, json={"rating": 4}, headers=auth(user_token))
    client.post("/api/v1/cars/%d/reviews" % SUNNY_ID, json={"rating": 2}, headers=auth(other_user_token))

    body = client.get("/api/v1/cars/%d/reviews" % SUNNY_ID).get_json()
    assert body["count"] == 2
    assert body["average"] == 3.0

    empty = client.get("/api/v1/cars/%d/reviews" % ATTO_ID).get_json()
    assert empty == {"average": None, "count": 0, "reviews": []}


@pytest.mark.parametrize("rating", [0, 6, -1, "5", 4.5, None])
def test_review_rating_validation(client, user_token, auth, rating):
    response = client.post(
        "/api/v1/cars/%d/reviews" % SUNNY_ID,
        json={"rating": rating, "comment": "x"},
        headers=auth(user_token),
    )
    assert response.status_code == 400
    assert response.get_json() == {"error": "rating must be a whole number from 1 to 5"}


def test_review_unknown_car_returns_404(client, user_token, auth):
    response = client.post(
        "/api/v1/cars/9999/reviews", json={"rating": 5}, headers=auth(user_token)
    )
    assert response.status_code == 404
    assert response.get_json() == {"error": "Car not found"}


def test_posting_a_review_requires_login(client, db):
    response = client.post("/api/v1/cars/%d/reviews" % SUNNY_ID, json={"rating": 5})
    assert response.status_code == 401


# --------------------------------------------------------------------------- #
# admin: stats and role checks
# --------------------------------------------------------------------------- #

def test_admin_stats_rejects_plain_users(client, user_token, auth):
    response = client.get("/api/v1/admin/stats", headers=auth(user_token))
    assert response.status_code == 403
    assert response.get_json() == {"error": "Forbidden"}


def test_admin_stats_allows_admin_and_staff(client, admin_token, staff_token, auth):
    for token in (admin_token, staff_token):
        response = client.get("/api/v1/admin/stats", headers=auth(token))
        assert response.status_code == 200


def test_admin_stats_counts_match_the_database(client, user_token, admin_token, auth):
    client.post("/api/v1/bookings", json=BOOKING, headers=auth(user_token))
    client.post("/api/v1/cars/%d/reviews" % SUNNY_ID, json={"rating": 5}, headers=auth(user_token))

    body = client.get("/api/v1/admin/stats", headers=auth(admin_token)).get_json()

    assert body["totals"]["users"] == 2          # the user fixture + the admin fixture
    assert body["totals"]["cars"] == TOTAL_SEEDED_CARS
    assert body["totals"]["bookings"] == 1
    assert body["totals"]["reviews"] == 1

    statuses = {row["status"]: row["total"] for row in body["bookings_by_status"]}
    assert statuses == {"pending": 1}

    showrooms = {row["name"]: row["total"] for row in body["bookings_by_showroom"]}
    assert showrooms["Nasr City"] == 1
    assert showrooms["Alexandria"] == 0
    assert len(showrooms) == 4

    categories = {row["name"]: row["total"] for row in body["cars_by_category"]}
    assert categories == {"Sedan": 4, "Electric": 2, "SUV": 2, "Sport": 1}


# --------------------------------------------------------------------------- #
# admin: booking status
# --------------------------------------------------------------------------- #

def test_update_booking_status(client, user_token, admin_token, auth):
    booking_id = client.post(
        "/api/v1/bookings", json=BOOKING, headers=auth(user_token)
    ).get_json()["id"]

    response = client.patch(
        "/api/v1/bookings/%d/status" % booking_id,
        json={"status": "confirmed"},
        headers=auth(admin_token),
    )
    assert response.status_code == 200
    assert response.get_json() == {"id": booking_id, "status": "confirmed"}

    rows = client.get("/api/v1/bookings", headers=auth(user_token)).get_json()
    assert rows[0]["status"] == "confirmed"


def test_staff_can_update_booking_status(client, user_token, staff_token, auth):
    booking_id = client.post(
        "/api/v1/bookings", json=BOOKING, headers=auth(user_token)
    ).get_json()["id"]

    response = client.patch(
        "/api/v1/bookings/%d/status" % booking_id,
        json={"status": "completed"},
        headers=auth(staff_token),
    )
    assert response.status_code == 200
    assert response.get_json()["status"] == "completed"


def test_update_booking_status_rejects_bad_status(client, user_token, admin_token, auth):
    booking_id = client.post(
        "/api/v1/bookings", json=BOOKING, headers=auth(user_token)
    ).get_json()["id"]

    response = client.patch(
        "/api/v1/bookings/%d/status" % booking_id,
        json={"status": "on hold"},
        headers=auth(admin_token),
    )
    assert response.status_code == 400
    assert response.get_json() == {"error": "Invalid status"}


def test_update_booking_status_unknown_booking(client, admin_token, auth):
    response = client.patch(
        "/api/v1/bookings/9999/status", json={"status": "confirmed"}, headers=auth(admin_token)
    )
    assert response.status_code == 404
    assert response.get_json() == {"error": "Booking not found"}


def test_update_booking_status_rejects_plain_users(client, user_token, auth):
    booking_id = client.post(
        "/api/v1/bookings", json=BOOKING, headers=auth(user_token)
    ).get_json()["id"]

    response = client.patch(
        "/api/v1/bookings/%d/status" % booking_id,
        json={"status": "cancelled"},
        headers=auth(user_token),
    )
    assert response.status_code == 403


# --------------------------------------------------------------------------- #
# admin: cars CRUD
# --------------------------------------------------------------------------- #

NEW_CAR = {
    "brand": "Nissan",
    "category": "SUV",
    "model": "X-Trail",
    "price": 1450000,
    "year": 2027,
    "image": "images/xtrail.png",
    "engine": "2500 CC",
    "horsepower": "184 HP",
    "transmission": "Automatic",
}


def test_create_car_as_admin(client, admin_token, auth):
    response = client.post("/api/v1/cars", json=NEW_CAR, headers=auth(admin_token))
    body = response.get_json()

    assert response.status_code == 201
    assert body["model"] == "X-Trail"
    assert body["brand"] == "Nissan"
    assert body["category"] == "SUV"
    assert body["price"] == 1450000.0
    assert body["year"] == 2027
    assert body["engine"] == "2500 CC"
    assert body["horsepower"] == "184 HP"

    listed = client.get("/api/v1/cars?per_page=50").get_json()
    assert listed["total"] == TOTAL_SEEDED_CARS + 1


@pytest.mark.parametrize("token_fixture", ["staff_token", "user_token"])
def test_create_car_rejects_non_admins(client, auth, request, token_fixture):
    token = request.getfixturevalue(token_fixture)
    response = client.post("/api/v1/cars", json=NEW_CAR, headers=auth(token))
    assert response.status_code == 403
    assert response.get_json() == {"error": "Forbidden"}


@pytest.mark.parametrize(
    "override",
    [
        {"brand": "Tesla"},        # brand must already exist
        {"category": "Truck"},     # category must already exist
        {"model": ""},
        {"price": 0},
        {"year": 0},
    ],
)
def test_create_car_validation(client, admin_token, auth, override):
    payload = dict(NEW_CAR, **override)
    response = client.post("/api/v1/cars", json=payload, headers=auth(admin_token))
    assert response.status_code == 400


def test_delete_car_as_admin(client, admin_token, auth):
    response = client.delete("/api/v1/cars/%d" % ATTO_ID, headers=auth(admin_token))
    assert response.status_code == 200
    assert response.get_json() == {"deleted": ATTO_ID}

    assert client.get("/api/v1/cars/%d" % ATTO_ID).status_code == 404
    assert client.get("/api/v1/cars").get_json()["total"] == TOTAL_SEEDED_CARS - 1


def test_delete_car_unknown_id(client, admin_token, auth):
    response = client.delete("/api/v1/cars/9999", headers=auth(admin_token))
    assert response.status_code == 404
    assert response.get_json() == {"error": "Car not found"}


def test_delete_car_rejects_non_admins(client, user_token, staff_token, auth):
    assert client.delete("/api/v1/cars/%d" % ATTO_ID, headers=auth(user_token)).status_code == 403
    assert client.delete("/api/v1/cars/%d" % ATTO_ID, headers=auth(staff_token)).status_code == 403


# --------------------------------------------------------------------------- #
# error handling
# --------------------------------------------------------------------------- #

def test_unknown_route_returns_json_404(client):
    response = client.get("/api/v1/does-not-exist")
    assert response.status_code == 404
    assert response.get_json() == {"error": "Not found"}


@pytest.mark.xfail(
    reason="list_cars() calls int() on the query string without a guard, so a "
           "non-numeric page raises ValueError and the catch-all handler turns "
           "it into a 500. A 400 would be the correct answer.",
    strict=False,
)
def test_non_numeric_page_returns_400(client):
    response = client.get("/api/v1/cars?page=abc")
    assert response.status_code == 400


@pytest.mark.xfail(
    reason="@app.errorhandler(Exception) also catches HTTPExceptions such as "
           "405 Method Not Allowed, so a wrong method answers 500 instead of 405.",
    strict=False,
)
def test_wrong_method_returns_405(client):
    response = client.post("/api/health")
    assert response.status_code == 405
