# CarVision

CarVision is a car showroom website with a Flask REST API behind it. Visitors can browse and search cars, open a car's details, save favorites, leave reviews and book a test drive. Staff and admins get a dashboard with totals and charts, can move bookings through their statuses, and admins can add or remove cars.

This is the Web Programming capstone project: a plain HTML/CSS/JavaScript front end, a plain Flask back end, and MySQL accessed with hand-written SQL.

## Stack

| Layer | What is used |
| --- | --- |
| Back end | Python, Flask, Flask-CORS |
| Database | MySQL, PyMySQL with plain SQL (`schema.sql`, `seed.sql`) |
| Auth | JWT access tokens (PyJWT) and bcrypt password hashing |
| Config | python-dotenv (`.env`) |
| Front end | HTML, CSS, vanilla JavaScript, no framework |
| Tests | pytest (Flask test client, separate test database) |

## Features

* Car listing with search by brand or model, category filter and pagination
* Car details page with specs (engine or battery capacity, horsepower, transmission)
* Sign up and log in, with the token kept in `localStorage`
* Test drive booking: car, showroom, date, time, phone and special requests
* Favorites per user
* Reviews with a 1 to 5 rating and an average per car
* Admin dashboard: totals, bookings by status, bookings by showroom, cars by category, all bookings with a status dropdown
* Chatbot widget on every page (front end only for now)

## API

Base URL: `http://127.0.0.1:5001/api/v1` while running locally. Protected routes need `Authorization: Bearer <token>`.

| Method | Path | Access | What it does |
| --- | --- | --- | --- |
| GET | `/api/health` | public | Health check, returns `{"status": "ok"}` |
| GET | `/api/v1/cars` | public | Car list. Query: `search`, `category`, `page`, `per_page` (max 50) |
| GET | `/api/v1/cars/<id>` | public | One car |
| POST | `/api/v1/auth/register` | public | Create an account |
| POST | `/api/v1/auth/login` | public | Get a token |
| GET | `/api/v1/cars/<id>/reviews` | public | Reviews plus average and count |
| POST | `/api/v1/cars/<id>/reviews` | user | Add a review |
| GET | `/api/v1/bookings` | user | Own bookings. Staff and admin see every booking |
| POST | `/api/v1/bookings` | user | Book a test drive |
| GET | `/api/v1/favorites` | user | Own favorites |
| POST | `/api/v1/favorites/<car_id>` | user | Add a favorite |
| DELETE | `/api/v1/favorites/<car_id>` | user | Remove a favorite |
| GET | `/api/v1/admin/stats` | admin, staff | Dashboard numbers |
| PATCH | `/api/v1/bookings/<id>/status` | admin, staff | Set `pending`, `confirmed`, `completed` or `cancelled` |
| POST | `/api/v1/cars` | admin | Add a car |
| DELETE | `/api/v1/cars/<id>` | admin | Delete a car |

The health route sits outside `/api/v1`, everything else is under it.

### Examples

Register:

```http
POST /api/v1/auth/register
Content-Type: application/json

{"full_name": "Adham Yasser", "email": "adham@example.com", "password": "at-least-8-chars"}
```

Returns `201` with `{"id": 1, "email": "adham@example.com", "role": "user"}`. An email that already exists returns `409`.

Log in:

```http
POST /api/v1/auth/login
Content-Type: application/json

{"email": "adham@example.com", "password": "at-least-8-chars"}
```

Returns `{"token": "<jwt>", "user": {"id": 1, "full_name": "Adham Yasser", "role": "user"}}`. Tokens are valid for 2 hours.

Book a test drive:

```http
POST /api/v1/bookings
Authorization: Bearer <jwt>
Content-Type: application/json

{
  "car_id": 1,
  "showroom": "Nasr City",
  "test_date": "2027-01-15",
  "test_time": "10:00 AM",
  "phone": "01000000000",
  "special_requests": "Please call before"
}
```

Returns `201` with `{"id": 1, "status": "pending"}`. `test_date` must be `YYYY-MM-DD`, and the showroom name has to match one of the seeded showrooms.

Every error comes back as JSON: `{"error": "message"}`.

## Roles

| Role | Can do |
| --- | --- |
| `user` | Browse, book, favorite, review. Only sees their own bookings |
| `staff` | Everything a user can, plus the stats page, every booking, and changing booking status |
| `admin` | Everything staff can, plus adding and deleting cars |

Registration always creates a `user`. To make an account an admin or staff member, change its role in MySQL:

```sql
UPDATE users
SET role_id = (SELECT id FROM roles WHERE name = 'admin')
WHERE email = 'adham@example.com';
```

## Setup

### 1. Database

```bash
mysql -u root -p -e "CREATE DATABASE carvision CHARACTER SET utf8mb4"
mysql -u root -p carvision < backend/schema.sql
mysql -u root -p carvision < backend/seed.sql
```

`seed.sql` adds the three roles, six brands, four categories, four showrooms and nine cars, so the site has content as soon as it starts.

### 2. Python environment

```bash
python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r backend/requirements.txt
```

### 3. Environment file

Create `backend/.env`:

```
DB_HOST=127.0.0.1
DB_USER=root
DB_PASSWORD=your_mysql_password
DB_NAME=carvision
JWT_SECRET=some_long_random_string
```

`JWT_SECRET` signs the tokens. Use a long random value, and a different one on the deployed site. `.env` must never be committed.

### 4. Run it

```bash
cd backend
python server.py
```

The API starts on `http://127.0.0.1:5001`. Then open `index.html` in a browser, or serve the front end:

```bash
python -m http.server 8000
```

and go to `http://127.0.0.1:8000`.

## Tests

```bash
pip install -r backend/requirements-dev.txt
cd backend
pytest -q
```

The suite has 67 cases over the real routes. It needs a running MySQL server and creates its own `carvision_test` database from `schema.sql` and `seed.sql`, which is rebuilt before every test, so the dev data in `carvision` is never touched. Connection details come from the same `DB_HOST`, `DB_USER` and `DB_PASSWORD`; the database name is always the test one.

## Deployment

Run the API with gunicorn instead of `python server.py`:

```bash
cd backend
gunicorn server:app --bind 0.0.0.0:$PORT --workers 2 --timeout 60
```

`server.py` imports `app` and both route modules, so `server:app` is the full application.

Set `DB_HOST`, `DB_USER`, `DB_PASSWORD`, `DB_NAME` and `JWT_SECRET` in the host's environment variables, and import `schema.sql` and `seed.sql` into the hosted database. Debug mode stays off: `server.py` and `app.py` call `app.run(port=5001)` without `debug=True`, so it only turns on if `FLASK_DEBUG=1` is set.

Before going live, change `API_URL` in `js/main.js`, `js/auth.js` and `js/admin.js` from `http://127.0.0.1:5001/api/v1` to the deployed API URL (or a relative `/api/v1` if the API serves the front end).

## Project structure

```
Car-Vision/
├── index.html            Home page
├── cars.html             Car listing with search and category filter
├── car-details.html      Single car
├── test-drive.html       Booking form
├── signup.html           Sign up / log in tabs
├── admin.html            Admin dashboard
├── css/style.css
├── js/
│   ├── main.js           API_URL, car loading, listing, hero slideshow
│   ├── details.js        Car details page
│   ├── booking.js        Test drive form
│   ├── auth.js           Register and login
│   ├── admin.js          Stats, charts, booking status
│   └── chatbot.js        Chatbot widget
├── images/
└── backend/
    ├── server.py         Entry point, imports the routes
    ├── app.py            App, DB helpers, auth decorator, public routes
    ├── routes_user.py    Favorites and reviews
    ├── routes_admin.py   Stats, booking status, car management
    ├── schema.sql        Tables
    ├── seed.sql          Roles, brands, categories, showrooms, cars
    ├── requirements.txt
    ├── requirements-dev.txt
    └── tests/
        ├── conftest.py   Fixtures and test database setup
        └── test_api.py   API tests
```

## Known limitations

* The chatbot is front end only and replies with a placeholder message.
* A token stays valid for 2 hours; there is no logout or revocation route.
* Deleting a car also deletes its bookings, favorites and reviews, because the foreign keys cascade.
* There is no rate limiting on login or registration.
* Car images are paths like `images/sunny.png`, stored as text in the database.
