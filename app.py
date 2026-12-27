"""CineSuggest – Flask application."""
import hmac
import os
import secrets
import sqlite3
from pathlib import Path
from urllib.parse import urlencode
from flask import Flask, abort, g, jsonify, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from recommendation import (MOVIES, LANGUAGES, MOODS, RATING_DATE, card_data, genres, language_counts,
                            movie_by_id, random_movie, recommend, search_movies, personalized)

app = Flask(__name__, instance_relative_config=True)
Path(app.instance_path).mkdir(parents=True, exist_ok=True)
# Retain a local development key across server restarts; use SECRET_KEY in production.
key_path = Path(app.instance_path) / ".secret_key"
key = os.environ.get("SECRET_KEY")
if not key:
    if not key_path.exists():
        key_path.write_text(secrets.token_hex(32), encoding="utf-8")
        try:
            key_path.chmod(0o600)
        except OSError:
            pass
    key = key_path.read_text(encoding="utf-8")
app.config.update(SECRET_KEY=key, DATABASE=str(Path(app.instance_path) / "cinesuggest.sqlite3"),
                  SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax",
                  SESSION_COOKIE_SECURE=os.environ.get("COOKIE_SECURE") == "1")


def db():
    if "db" not in g:
        g.db = sqlite3.connect(app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


@app.teardown_appcontext
def close_db(_error):
    connection = g.pop("db", None)
    if connection is not None:
        connection.close()


def init_db():
    db().executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS favorites (
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            movie_id TEXT NOT NULL,
            PRIMARY KEY (user_id, movie_id)
        );
        CREATE TABLE IF NOT EXISTS ratings (
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            movie_id TEXT NOT NULL,
            stars INTEGER NOT NULL CHECK (stars BETWEEN 1 AND 5),
            PRIMARY KEY (user_id, movie_id)
        );
    """)
    db().commit()


def csrf_token():
    if "_csrf" not in session:
        session["_csrf"] = secrets.token_urlsafe(24)
    return session["_csrf"]


@app.before_request
def clean_page_url():
    """Remove marketing/tracking parameters without altering search or filters."""
    if request.method != "GET" or request.endpoint is None or request.endpoint == "static" or request.path.startswith("/api/"):
        return
    params = request.args.items(multi=True)
    cleaned = [(key, value) for key, value in params
               if not key.lower().startswith("utm_")
               and key.lower() not in {"gclid", "fbclid", "msclkid", "dclid", "mc_cid", "mc_eid"}]
    if len(cleaned) != sum(1 for _ in request.args.items(multi=True)):
        path = url_for(request.endpoint, **(request.view_args or {}))
        if cleaned:
            path += "?" + urlencode(cleaned)
        return redirect(path, code=302)


@app.after_request
def set_referrer_policy(response):
    # Do not pass the local address or search query to external reference sites.
    response.headers["Referrer-Policy"] = "no-referrer"
    return response


@app.before_request
def check_csrf():
    if request.method == "POST":
        supplied = request.headers.get("X-CSRF-Token") or request.form.get("csrf_token", "")
        expected = session.get("_csrf", "")
        if not expected or not hmac.compare_digest(str(supplied), expected):
            abort(400, "Invalid request token. Refresh the page and try again.")


def favorite_ids():
    if session.get("user_id"):
        return [r["movie_id"] for r in db().execute(
            "SELECT movie_id FROM favorites WHERE user_id = ?", (session["user_id"],))]
    return session.get("guest_favorites", [])


def user_ratings():
    if session.get("user_id"):
        return {r["movie_id"]: r["stars"] for r in db().execute(
            "SELECT movie_id, stars FROM ratings WHERE user_id = ?", (session["user_id"],))}
    return session.get("guest_ratings", {})


@app.context_processor
def template_globals():
    return {"csrf_token": csrf_token, "user_name": session.get("name"), "all_genres": genres(),
            "favorite_ids": favorite_ids(), "user_ratings": user_ratings(), "languages": LANGUAGES,
            "moods": MOODS, "language_counts": language_counts(), "movie_count": len(MOVIES), "rating_date": RATING_DATE}


@app.get("/")
def home():
    return render_template("index.html", page="home")


@app.get("/explore")
def explore():
    return render_template("index.html", page="explore")


@app.get("/genres")
def genre_page():
    return render_template("index.html", page="genres")


@app.get("/favorites")
def favorites_page():
    return render_template("index.html", page="favorites")


@app.get("/for-you")
def for_you():
    return render_template("index.html", page="for-you")


@app.get("/about")
def about():
    return render_template("about.html", page="about")


@app.get("/movie/<movie_id>")
def movie_detail(movie_id):
    movie = movie_by_id(movie_id)
    if not movie:
        abort(404)
    return render_template("detail.html", page="detail", movie=card_data(movie),
                           similar=[card_data(m) for m in recommend(movie_id)])


def filters():
    genre = request.args.get("genre", "")
    language = request.args.get("language", "")
    mood = request.args.get("mood", "")
    if genre not in genres():
        genre = ""
    if language not in LANGUAGES:
        language = ""
    if mood not in MOODS:
        mood = ""
    try:
        minimum = float(request.args.get("rating", 0))
        if not 0 <= minimum <= 10:
            minimum = 0
    except ValueError:
        minimum = 0
    return {"genre": genre, "min_rating": minimum, "language": language, "mood": mood}


@app.get("/api/movies")
def movies_api():
    selected = filters()
    query = request.args.get("q", "").strip()[:120]
    results = search_movies(query=query, sort=request.args.get("sort", "popular"), **selected)
    personalized_active = False
    if request.args.get("favorites") == "1":
        saved = set(favorite_ids())
        results = [m for m in results if m["id"] in saved]
    elif request.args.get("personal") == "1":
        results, personalized_active = personalized(user_ratings(), favorite_ids(), limit=len(MOVIES), **selected)
        if query:
            matching = {m["id"] for m in search_movies(query=query)}
            results = [m for m in results if m["id"] in matching]
    suggestions = recommend(results[0]["id"], **selected) if query and results and request.args.get("favorites") != "1" else []
    # Page in batches to keep the homepage responsive even with a large catalog.
    try:
        offset = max(0, int(request.args.get("offset", 0)))
    except ValueError:
        offset = 0
    # Popular picks mix the three language collections on the first page.
    if request.args.get("balanced") == "1" and not query and not any(selected.values()):
        by_language = {language: [m for m in results if m["language"] == language] for language in LANGUAGES}
        results = [by_language[l][i] for i in range(max(map(len,by_language.values()), default=0))
                   for l in LANGUAGES if i < len(by_language[l])]
    return jsonify(movies=[card_data(m) for m in results[offset:offset+16]],
                   total=len(results), has_more=offset+16 < len(results),
                   suggestions=[card_data(m) for m in suggestions],
                   favorite_ids=favorite_ids(), user_ratings=user_ratings(),
                   personalized=personalized_active)


@app.get("/api/random")
def random_api():
    movie = random_movie(**filters())
    return (jsonify(movie=card_data(movie)) if movie else
            (jsonify(error="No movies match these filters."), 404))


@app.post("/api/ratings/<movie_id>")
def set_rating(movie_id):
    if not movie_by_id(movie_id):
        return jsonify(error="Movie not found."), 404
    data = request.get_json(silent=True) or {}
    stars = data.get("stars")
    if not isinstance(stars, int) or isinstance(stars, bool) or not 0 <= stars <= 5:
        return jsonify(error="Choose 1–5 stars, or 0 to clear."), 400
    if session.get("user_id"):
        user_id = session["user_id"]
        if stars:
            db().execute("INSERT INTO ratings VALUES (?, ?, ?) ON CONFLICT(user_id, movie_id) DO UPDATE SET stars=excluded.stars",
                         (user_id, movie_id, stars))
        else:
            db().execute("DELETE FROM ratings WHERE user_id=? AND movie_id=?", (user_id, movie_id))
        db().commit()
    else:
        ratings = dict(user_ratings())
        if stars:
            ratings[movie_id] = stars
        else:
            ratings.pop(movie_id, None)
        session["guest_ratings"] = ratings
    return jsonify(stars=stars, count=len(user_ratings()))


@app.post("/api/favorites/<movie_id>")
def toggle_favorite(movie_id):
    if not movie_by_id(movie_id):
        return jsonify(error="Movie not found."), 404
    saved = set(favorite_ids())
    added = movie_id not in saved
    if session.get("user_id"):
        user_id = session["user_id"]
        if added:
            db().execute("INSERT OR IGNORE INTO favorites VALUES (?, ?)", (user_id, movie_id))
        else:
            db().execute("DELETE FROM favorites WHERE user_id = ? AND movie_id = ?", (user_id, movie_id))
        db().commit()
    else:
        if added:
            saved.add(movie_id)
        else:
            saved.discard(movie_id)
        session["guest_favorites"] = sorted(saved)
    return jsonify(saved=added, count=len(favorite_ids()))


def login_user(user):
    guest = session.get("guest_favorites", [])
    if guest:
        db().executemany("INSERT OR IGNORE INTO favorites VALUES (?, ?)",
                        [(user["id"], m) for m in guest if movie_by_id(m)])
        db().commit()
    guest_ratings = session.get("guest_ratings", {})
    if guest_ratings:
        db().executemany("INSERT INTO ratings VALUES (?, ?, ?) ON CONFLICT(user_id, movie_id) DO UPDATE SET stars=excluded.stars",
                         [(user["id"], mid, stars) for mid, stars in guest_ratings.items() if movie_by_id(mid)])
        db().commit()
    session.clear()
    session["user_id"] = user["id"]
    session["name"] = user["name"]


@app.route("/login", methods=["GET", "POST"])
def login():
    error = ""
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = db().execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        if user and check_password_hash(user["password_hash"], password):
            login_user(user)
            return redirect(url_for("home"))
        error = "Email or password is incorrect."
    return render_template("auth.html", page="login", error=error, mode="login")


@app.route("/signup", methods=["GET", "POST"])
def signup():
    error = ""
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        if not 1 <= len(name) <= 80 or "@" not in email or len(email) > 254 or not 8 <= len(password) <= 128:
            error = "Enter a valid name, email and password of 8–128 characters."
        else:
            try:
                cursor = db().execute("INSERT INTO users (name,email,password_hash) VALUES (?,?,?)",
                                      (name, email, generate_password_hash(password)))
                db().commit()
                user = db().execute("SELECT * FROM users WHERE id = ?", (cursor.lastrowid,)).fetchone()
                login_user(user)
                return redirect(url_for("home"))
            except sqlite3.IntegrityError:
                error = "That email is already registered."
    return render_template("auth.html", page="signup", error=error, mode="signup")


@app.post("/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))


@app.errorhandler(404)
def not_found(_error):
    return render_template("404.html", page="error"), 404


with app.app_context():
    init_db()

if __name__ == "__main__":
    app.run(debug=os.environ.get("FLASK_DEBUG") == "1", host="127.0.0.1", port=5000)
