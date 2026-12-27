"""CineSuggest — content-based movie recommender.

TF-IDF turns genre, themes and director text into numerical vectors.
Cosine similarity compares those vectors. Personal recommendations then
use the user's explicit 1–5-star ratings and favorites, not other users.
"""
import json
import re
import unicodedata
from collections import Counter
from pathlib import Path
from random import choice

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

ROOT = Path(__file__).parent
MOVIES = json.loads((ROOT / "data" / "movies.json").read_text(encoding="utf-8"))
RATINGS_PATH = ROOT / "data" / "ratings_snapshot.json"
snap = json.loads(RATINGS_PATH.read_text(encoding="utf-8")) if RATINGS_PATH.is_file() else {}
RATING_DATE = snap.get("snapshot_date", "")
for movie in MOVIES:
    stats = snap.get("movies", {}).get(movie["id"], {})
    movie["rating"] = stats.get("rating")
    movie["popularity"] = stats.get("popularity", 0)
MOVIE_INDEX = {m["id"]: i for i, m in enumerate(MOVIES)}
LANGUAGES = ("Hindi", "Marathi", "English")
MOODS = {
    "Feel-good": {"Comedy", "Family", "Animation"},
    "Exciting": {"Action", "Adventure", "Sci-Fi", "Sport"},
    "Emotional": {"Romance", "Drama", "Music"},
    "Suspenseful": {"Thriller", "Mystery", "Crime", "Horror"},
    "Inspiring": {"History", "Sport", "Drama"},
}


def normalize(value):
    # Ignore punctuation, case and spacing (e.g. "Mumbai-Pune-Mumbai").
    return " ".join(re.findall(r"\w+", unicodedata.normalize("NFKC", value).casefold()))


def token(prefix, value):
    return prefix + "_" + normalize(value).replace(" ", "_")


def feature_text(movie):
    # Repeating genre tokens gives genres more influence than a single keyword.
    gs = [token("genre", g) for g in movie["genres"]]
    tags = [token("theme", k) for k in movie["keywords"]]
    director = [token("director", d) for d in movie.get("director", "").split(",") if d.strip() and d != "Not listed"]
    return " ".join(gs * 3 + tags * 2 + director)


vectorizer = TfidfVectorizer(token_pattern=r"(?u)\b\w+\b", lowercase=True)
feature_matrix = vectorizer.fit_transform([feature_text(m) for m in MOVIES])
similarity_matrix = cosine_similarity(feature_matrix)


def movie_by_id(movie_id):
    index = MOVIE_INDEX.get(movie_id)
    return MOVIES[index] if index is not None else None


def genres():
    return sorted({g for m in MOVIES for g in m["genres"]})


def language_counts():
    return dict(Counter(m["language"] for m in MOVIES))


def card_data(movie):
    filename = movie.get("local_poster", "")
    local = ROOT / "static" / "images" / filename
    return {
        **movie,
        "poster_url": "/static/images/" + filename if filename and local.is_file() else movie.get("poster_source", ""),
        "poster_fallback_url": movie.get("poster_source", ""),
    }


def search_movies(query="", genre="", min_rating=0, sort="popular", language="", mood=""):
    query = normalize(query)
    mood_genres = MOODS.get(mood, set())
    items = [m for m in MOVIES if query in normalize(m["title"])
             and (not genre or genre in m["genres"])
             and (not language or m["language"] == language)
             and (not mood_genres or mood_genres.intersection(m["genres"]))
             and (not min_rating or (m.get("rating") or 0) >= min_rating)]
    keys = {"popular": lambda m: (m.get("popularity", 0), m.get("rating") or 0),
            "newest": lambda m: (m["year"], m.get("popularity", 0)),
            "oldest": lambda m: (-m["year"], m.get("popularity", 0)),
            "rating": lambda m: (m.get("rating") or 0, m.get("popularity", 0))}
    return sorted(items, key=keys.get(sort, keys["popular"]), reverse=True)


def _reason(seed, candidate):
    shared_genres = sorted(set(seed["genres"]) & set(candidate["genres"]))
    shared_themes = sorted(set(seed["keywords"]) & set(candidate["keywords"]))[:3]
    reasons = []
    if shared_genres:
        reasons.append("Shared genres: " + ", ".join(shared_genres))
    if shared_themes:
        reasons.append("Themes: " + ", ".join(shared_themes))
    if seed.get("director") == candidate.get("director") and seed.get("director") != "Not listed":
        reasons.append("Same director")
    return " · ".join(reasons) or "Related content features"


def recommend(movie_id, limit=8, genre="", min_rating=0, language="", mood=""):
    seed = movie_by_id(movie_id)
    if not seed:
        return []
    row = similarity_matrix[MOVIE_INDEX[movie_id]]
    candidates = [m for m in search_movies(genre=genre, min_rating=min_rating, language=language, mood=mood)
                  if m["id"] != movie_id and row[MOVIE_INDEX[m["id"]]] > 0]
    candidates.sort(key=lambda m: (row[MOVIE_INDEX[m["id"]]], m.get("rating") or 0, m.get("popularity", 0)), reverse=True)
    return [{**m, "similarity": round(float(row[MOVIE_INDEX[m["id"]]]) * 100),
             "reason": _reason(seed, m)} for m in candidates[:limit]]


def personalized(ratings, favorites, limit=24, genre="", min_rating=0, language="", mood=""):
    """Positive preferences reward similar films; low ratings softly penalize them."""
    signals = {movie_id: (int(stars) - 3) / 2 for movie_id, stars in ratings.items()
               if movie_id in MOVIE_INDEX and int(stars) != 3}
    for mid in favorites:
        if mid in MOVIE_INDEX and mid not in ratings:
            signals[mid] = .5
    seen = set(ratings) | set(favorites)
    candidates = [m for m in search_movies(genre=genre, min_rating=min_rating, language=language, mood=mood)
                  if m["id"] not in seen]
    positive = {mid: weight for mid, weight in signals.items() if weight > 0}
    if not positive and not signals:
        return candidates[:limit], False
    scored = []
    for movie in candidates:
        idx = MOVIE_INDEX[movie["id"]]
        affinity = sum(weight * similarity_matrix[MOVIE_INDEX[mid], idx] for mid, weight in signals.items())
        affinity /= sum(abs(w) for w in signals.values())
        best = max(positive, key=lambda mid: similarity_matrix[MOVIE_INDEX[mid], idx], default=None)
        if best and similarity_matrix[MOVIE_INDEX[best], idx] > 0:
            reason = "Because you liked " + movie_by_id(best)["title"] + " · " + _reason(movie_by_id(best), movie)
        elif positive:
            reason = "Explore something new beyond your current favorites"
        else:
            reason = "Adjusted using your low ratings"
        scored.append((float(affinity), movie.get("rating") or 0, movie.get("popularity", 0),
                       {**movie, "reason": reason}))
    scored.sort(key=lambda item: item[:3], reverse=True)
    return [m for _, _, _, m in scored[:limit]], True


def random_movie(genre="", min_rating=0, language="", mood=""):
    candidates = search_movies(genre=genre, min_rating=min_rating, language=language, mood=mood)
    return choice(candidates) if candidates else None
