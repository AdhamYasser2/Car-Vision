import json
import os
import time
import urllib.error
import urllib.request

from flask import jsonify, request

from app import app, error, query, CAR_SQL, car_json


# Gemini API reference: https://ai.google.dev/api/generate-content
# Model list and pricing: https://ai.google.dev/gemini-api/docs/models
# gemini-3.8-flash is a current Flash model and it is free on the free tier.

GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/{}:generateContent"
DEFAULT_MODEL = "gemini-3.8-flash"

MAX_MESSAGE_CHARS = 500
MAX_HISTORY_TURNS = 6
TIMEOUT_SECONDS = 20
DETAIL_CHARS = 400

# Small in-memory limit so a public page cannot burn the Gemini quota.
RATE_LIMIT = 60
RATE_WINDOW_SECONDS = 600
recent_requests = {}

SYSTEM_PROMPT = (
    "You are CarVision AI, the assistant on the CarVision car showroom website in Egypt. "
    "Prices are in Egyptian pounds (EGP).\n"
    "Answer only about cars and this catalogue. Keep every answer to 2-4 short sentences. "
    "Recommend only cars from the catalogue below, using their real price and specs. "
    "Never invent a car, a price or a spec. If nothing in the catalogue fits, say so and "
    "offer the closest option. If the question is not about cars, say you can only help "
    "with cars on CarVision.\n\n"
    "Catalogue (brand, model, category, year, price in EGP, engine or battery, horsepower, "
    "transmission):\n"
)


def catalogue_lines():
    rows = query(CAR_SQL + " ORDER BY c.price ASC")
    lines = []
    for r in rows:
        car = car_json(r)
        power = car["batteryCapacity"] or car["engine"] or "n/a"
        lines.append("- {}, {}, {}, {}, {:.0f} EGP, {}, {}, {}".format(
            car["brand"], car["model"], car["category"], car["year"], car["price"],
            power, car["horsepower"], car["transmission"]))
    return lines


def system_prompt():
    return SYSTEM_PROMPT + "\n".join(catalogue_lines())


def build_contents(message, history):
    contents = []
    for turn in history[-MAX_HISTORY_TURNS:]:
        if not isinstance(turn, dict):
            continue
        role = turn.get("role")
        text = (turn.get("text") or "").strip()
        if not text or role not in ("user", "model"):
            continue
        contents.append({
            "role": role,
            "parts": [{"text": text[:MAX_MESSAGE_CHARS]}],
        })
    # The conversation has to start with the user, so drop leading bot turns.
    while contents and contents[0]["role"] == "model":
        contents.pop(0)
    contents.append({"role": "user", "parts": [{"text": message}]})
    return contents


def reply_text(data):
    candidates = data.get("candidates") or []
    if not candidates:
        return ""
    parts = (candidates[0].get("content") or {}).get("parts") or []
    return "".join(part.get("text", "") for part in parts).strip()


def ask_gemini(api_key, model, contents, instructions):
    body = {
        "systemInstruction": {"parts": [{"text": instructions}]},
        "contents": contents,
        "generationConfig": {"maxOutputTokens": 300},
    }
    req = urllib.request.Request(
        GEMINI_URL.format(model),
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json", "x-goog-api-key": api_key},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=TIMEOUT_SECONDS) as response:
        data = json.loads(response.read().decode("utf-8"))
    return reply_text(data)


def client_ip():
    # Behind the hosting proxy every request comes from the proxy address, so
    # the real visitor is the first address in X-Forwarded-For.
    forwarded = request.headers.get("X-Forwarded-For", "")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.remote_addr or "unknown"


def too_many_requests(ip):
    now = time.time()
    hits = [t for t in recent_requests.get(ip, []) if now - t < RATE_WINDOW_SECONDS]
    hits.append(now)
    recent_requests[ip] = hits
    return len(hits) > RATE_LIMIT


@app.post("/api/v1/chat")
def chat():
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        return error("Chat is not configured: GEMINI_API_KEY is missing on the server", 503)

    if too_many_requests(client_ip()):
        return error("Too many messages, please wait a few minutes", 429)

    d = request.get_json(silent=True) or {}
    message = (d.get("message") or "").strip()
    if not message:
        return error("message is required", 400)
    if len(message) > MAX_MESSAGE_CHARS:
        return error("message must be %d characters or fewer" % MAX_MESSAGE_CHARS, 400)

    history = d.get("history")
    if not isinstance(history, list):
        history = []

    try:
        reply = ask_gemini(api_key, os.getenv("GEMINI_MODEL", DEFAULT_MODEL),
                           build_contents(message, history), system_prompt())
    except urllib.error.HTTPError as exc:
        # Google answered with an error: keep its message so the cause is visible.
        try:
            detail = exc.read().decode("utf-8", "replace")
        except Exception:
            detail = str(exc)
        app.logger.warning("Gemini HTTP %s: %s", exc.code, detail[:DETAIL_CHARS])
        return jsonify({
            "error": "The assistant is unavailable right now, please try again",
            "detail": detail[:DETAIL_CHARS],
        }), 502
    except (urllib.error.URLError, TimeoutError, ValueError) as exc:
        app.logger.warning("Gemini request failed: %s", exc)
        return jsonify({
            "error": "The assistant is unavailable right now, please try again",
            "detail": str(exc)[:DETAIL_CHARS],
        }), 502

    if not reply:
        return error("The assistant did not return an answer, please try again", 502)
    return jsonify({"reply": reply})
