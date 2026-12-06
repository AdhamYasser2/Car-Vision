"""Pytest fixtures for the CarVision backend API.

Run from the backend/ folder:

    pip install -r requirements-dev.txt
    pytest -q

The suite runs against a real MySQL server, but never against the dev
database. Everything happens in TEST_DB_NAME (default: carvision_test), which
is rebuilt from schema.sql + seed.sql before every test, so each test starts
from the 9 seeded cars and an empty users/bookings/favorites/reviews set.

Connection settings come from the same DB_HOST / DB_USER / DB_PASSWORD
environment variables (or .env) that app.py already uses. DB_NAME is forced to
the test database here, so a stale .env cannot point the tests at real data.
"""

import os
import re
import sys
from pathlib import Path

import bcrypt
import pymysql
import pytest

BACKEND_DIR = Path(__file__).resolve().parents[1]
SCHEMA_FILE = BACKEND_DIR / "schema.sql"
SEED_FILE = BACKEND_DIR / "seed.sql"

# app.py is imported as a top-level module ("import app"), so backend/ has to be
# importable no matter which folder pytest was started from.
sys.path.insert(0, str(BACKEND_DIR))

TEST_DB_NAME = os.getenv("TEST_DB_NAME", "carvision_test")
if not re.fullmatch(r"[A-Za-z0-9_]+", TEST_DB_NAME):
    raise RuntimeError("TEST_DB_NAME must be a plain database name")

# DB_NAME is set before app.py runs load_dotenv(), because load_dotenv() never
# overwrites a variable that already exists. DB_HOST / DB_USER / DB_PASSWORD are
# deliberately left alone so the real credentials from .env are used.
os.environ["DB_NAME"] = TEST_DB_NAME

import app as app_module  # noqa: E402
import routes_admin  # noqa: E402,F401  (registers the admin routes on the app)
import routes_user  # noqa: E402,F401  (registers the favorites/reviews routes)

# Fallbacks, applied only when .env did not supply them.
for _name, _default in (("DB_HOST", "127.0.0.1"), ("DB_USER", "root"), ("DB_PASSWORD", "")):
    if not os.environ.get(_name):
        os.environ[_name] = _default
if not app_module.JWT_SECRET:
    app_module.JWT_SECRET = "carvision-tests-only-secret"

PASSWORD = "Passw0rd123"

# Child tables first: they hold the foreign keys.
TABLES = [
    "reviews",
    "favorites",
    "bookings",
    "car_showrooms",
    "cars",
    "showrooms",
    "categories",
    "brands",
    "users",
    "roles",
]


def connect(database=None):
    """Same connection settings as app.db(), optionally on another schema."""
    return pymysql.connect(
        host=os.environ["DB_HOST"],
        user=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
        database=database,
        cursorclass=pymysql.cursors.DictCursor,
        autocommit=True,
    )


def run_sql_file(path):
    """Execute every statement in schema.sql or seed.sql against the test DB."""
    lines = [line for line in path.read_text(encoding="utf-8").splitlines()
             if not line.strip().startswith("--")]
    conn = connect(TEST_DB_NAME)
    try:
        with conn.cursor() as cur:
            for statement in "\n".join(lines).split(";"):
                if statement.strip():
                    cur.execute(statement)
    finally:
        conn.close()


def connect_or_exit(database=None):
    try:
        return connect(database)
    except pymysql.MySQLError as exc:
        pytest.exit(
            "The tests need a running MySQL server ({}@{}). Start MySQL, or set "
            "DB_HOST / DB_USER / DB_PASSWORD, then run pytest again.\n{}".format(
                os.environ["DB_USER"], os.environ["DB_HOST"], exc
            ),
            returncode=1,
        )


def rebuild_database():
    server = connect_or_exit()
    try:
        with server.cursor() as cur:
            cur.execute(
                "CREATE DATABASE IF NOT EXISTS `{}` CHARACTER SET utf8mb4".format(TEST_DB_NAME)
            )
    finally:
        server.close()

    conn = connect_or_exit(TEST_DB_NAME)
    try:
        with conn.cursor() as cur:
            cur.execute("SET FOREIGN_KEY_CHECKS = 0")
            for table in TABLES:
                cur.execute("DROP TABLE IF EXISTS `{}`".format(table))
            cur.execute("SET FOREIGN_KEY_CHECKS = 1")
    finally:
        conn.close()

    run_sql_file(SCHEMA_FILE)
    run_sql_file(SEED_FILE)


def create_user(email, role="user", full_name="Test User", password=PASSWORD):
    """Insert a user directly, through the app's own execute() helper."""
    hashed = bcrypt.hashpw(password.encode(), bcrypt.gensalt(rounds=4)).decode()
    return app_module.execute(
        "INSERT INTO users (full_name, email, password_hash, role_id) "
        "VALUES (%s, %s, %s, (SELECT id FROM roles WHERE name = %s))",
        [full_name, email, hashed, role],
    )


def login(client, email, password=PASSWORD):
    response = client.post(
        "/api/v1/auth/login", json={"email": email, "password": password}
    )
    assert response.status_code == 200, response.get_json()
    return response.get_json()["token"]


@pytest.fixture()
def db():
    """Fresh schema + seed data for every single test."""
    rebuild_database()
    assert os.environ["DB_NAME"] == TEST_DB_NAME
    return TEST_DB_NAME


@pytest.fixture()
def client(db):
    # PROPAGATE_EXCEPTIONS=False keeps the app's own error handlers in charge,
    # which is what the browser sees in production. Without it, Flask would
    # re-raise inside the test client and hide the JSON error responses.
    app_module.app.config.update(TESTING=True, PROPAGATE_EXCEPTIONS=False)
    with app_module.app.test_client() as test_client:
        yield test_client


@pytest.fixture()
def auth():
    """auth(token) -> header dict for the protected routes."""
    return lambda token: {"Authorization": "Bearer " + token}


@pytest.fixture()
def user_token(client):
    create_user("user@example.com", full_name="User One")
    return login(client, "user@example.com")


@pytest.fixture()
def other_user_token(client):
    create_user("other@example.com", full_name="User Two")
    return login(client, "other@example.com")


@pytest.fixture()
def admin_token(client):
    create_user("admin@example.com", role="admin", full_name="Admin User")
    return login(client, "admin@example.com")


@pytest.fixture()
def staff_token(client):
    create_user("staff@example.com", role="staff", full_name="Staff User")
    return login(client, "staff@example.com")
