"""Optional: refresh IMDb ratings locally for non-commercial educational use.

Run from the repository: python tools/refresh_ratings.py
The raw IMDb TSV is streamed, not retained. The generated snapshot is ignored
by Git; check IMDb's non-commercial terms before using it.
"""
import gzip
import json
from datetime import date
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
MOVIES = json.loads((ROOT / "data/movies.json").read_text(encoding="utf-8"))
URL = "https://datasets.imdbws.com/title.ratings.tsv.gz"
needed = {movie["imdb"]: movie["id"] for movie in MOVIES if movie.get("imdb")}
snapshot = {}
print("Downloading IMDb title ratings for local educational use...")
with urlopen(URL, timeout=90) as response:
    with gzip.GzipFile(fileobj=response) as compressed:
        next(compressed)
        for line in compressed:
            title_id, rating, votes = line.decode("utf-8").strip().split("\t")
            if title_id in needed:
                snapshot[needed[title_id]] = {"rating": float(rating), "popularity": int(votes)}
out = ROOT / "data/ratings_snapshot.json"
out.write_text(json.dumps({"source": URL, "snapshot_date": date.today().isoformat(),
                           "movies": snapshot}, indent=2), encoding="utf-8")
print("Saved", len(snapshot), "ratings to", out)
