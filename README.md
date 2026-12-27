# CineSuggest — Movie Recommendation System

A beginner-friendly AI-domain internship project that recommends movies in Hindi,
Marathi and English using **content-based filtering**, Python, Flask and scikit-learn.
The responsive Midnight Aurora interface is inspired by a starry, glassmorphism
dashboard, without a movie-scene hero.

## Catalog and features

- 101 films: 32 Hindi, 36 Marathi, 33 English. All 101 local posters are included
  in the educational project ZIP; a public source-code checkout can use remote
  poster source links or title placeholders.
- Search, language and genre filters, mood choices, rating filter and sorting.
- Random recommendation based on language, genre, mood and rating filters.
- Independent movie detail page: overview, poster, cast, director, runtime, genre,
  release year and similar movies.
- 1–5-star personal ratings; save, change or clear them. Favorites and ratings
  influence the **For You** page.
- Guest sessions; SQLite stores signed-in users, favorites and ratings.
- Loading, empty states, pagination, mobile navigation and cookie choices.
- Explanations of shared genres/themes and cosine similarity on recommended movies.

## Website navigation

- **Home:** search for a film, choose a mood, or click Surprise me to open a
  random film matching the active language, genre, mood and IMDb rating filters.
- **Explore:** browse the complete catalog and use the search and sorting options.
- **Genres:** select a movie type (e.g. comedy, horror or thriller).
- **For You:** see new recommendations shaped by personal 1–5-star ratings
  and favorites.
- **Favorites:** a saved movie watchlist, using the heart button on each card.
- **Movie details:** read the overview and cast, give a personal rating, and see
  similar titles. External references open the IMDb listing or film information
  source in a separate tab; they are information links, not streaming links.
- **About:** project purpose, feature explanations, algorithm workflow, tech
  stack, data sources and limitations.

Page URLs automatically remove standard campaign-tracking parameters while
preserving search and filter parameters. The site sets a no-referrer policy
for external reference links. Run the local server and type the clean local
address directly in a browser.

## Quick start: Windows and VS Code

1. Extract the ZIP. Open the **cinesuggest** folder in VS Code (the folder containing
   `app.py`).
2. Verify Python is available in the VS Code PowerShell terminal:

   ```powershell
   py --version
   ```

   If `py` is missing, install Python 3.12 or 3.13 from
   https://www.python.org/downloads/windows/ and select **Add Python to PATH**
   when offered. Restart VS Code after installation.
3. Create a virtual environment, install the packages and start the server:

   ```powershell
   py -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   .\.venv\Scripts\python.exe app.py
   ```

   If only `python` works, use `python -m venv .venv` for the first command.
   The leading `.\` in the second and third commands is required for this
   PowerShell project-local executable.

   Alternatively, double-click `run_windows.bat` to create the environment,
   install dependencies and run the server.
4. In your browser visit http://127.0.0.1:5000.
5. Stop the Flask server using Ctrl+C.

macOS/Linux:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python app.py
```

No API key or external database server is required. SQLite initializes automatically.
Internet is required for the initial dependency installation, Google Fonts and
any remote images not cached locally.

## Project structure

```text
cinesuggest/
├── app.py                     Flask routes, auth, database, JSON endpoints
├── recommendation.py          TF-IDF, cosine similarity, preferences
├── requirements.txt           Flask and scikit-learn
├── run_windows.bat             Optional Windows launcher
├── data/
│   ├── movies.json             Curated movie metadata, genres and themes
│   └── ratings_snapshot.json   Local IMDb rating/vote snapshot (not for GitHub)
├── templates/                  Jinja HTML templates, reusable movie card
│   ├── base.html
│   ├── index.html
│   ├── detail.html
│   ├── card.html
│   ├── auth.html
│   ├── about.html
│   └── 404.html
├── static/
│   ├── css/style.css
│   ├── js/app.js
│   ├── background/starry-night.jpg
│   └── images/                 Local poster cache (not for GitHub)
├── tools/refresh_ratings.py    Optional local rating-data refresh
├── tests/test_app.py            Backend and recommender test suite
├── PROJECT_GUIDE.md            Beginner explanation / viva notes
└── GITHUB_PUBLISHING.md         Source-code submission instructions
```

The `instance/` directory is generated when Flask starts. It contains a local
SQLite database and session secret and must never be committed.

## Algorithm

### 1. Content-based filtering

Each movie has a list of genres, themes/keywords, and director(s).
The features are converted into normalized prefixed tokens. Genre tokens repeat
three times, theme tokens repeat twice and director tokens once, so the genres and
themes have a larger influence. `TfidfVectorizer` converts each movie's feature text
into a sparse numerical vector. `cosine_similarity` computes all pairwise similarities.

The cosine similarity equation is:

```text
similarity(A, B) = dot(A, B) / (norm(A) * norm(B))
```

For this nonnegative TF-IDF data, scores lie from 0 to 1 (floating-point roundoff
is possible). Higher scores indicate more shared content. The application shows
a rounded percentage for **similarity**, not prediction accuracy or a probability
of liking the movie. The seed film is excluded, and results are ranked by
similarity, then stored rating and vote count.

### 2. Personal rating-based recommendations

A user gives 1–5 stars on a movie details page. Ratings above 3 provide positive
feedback, below 3 provide negative feedback, and 3 is neutral. A favorite gives
positive feedback unless the user explicitly rated that film.

The engine calculates each unseen candidate's weighted cosine similarity to
the feedback films. Negative feedback reduces affinity; positive feedback boosts
it. The weighted result is normalized by the total absolute feedback weight.
Already rated and saved films are not suggested on For You. New users see a
popular starting list.

This is transparent **content-based personalization**, not collaborative filtering,
deep learning, generative AI or a model trained on a huge user–movie ratings matrix.

## Evaluation and demo

Run the backend tests from the folder containing app.py:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Suggested demo:
1. Open the homepage and accept cookies.
2. Select Marathi, then browse Sairat, Natsamrat and other titles.
3. Search Sairat; confirm the similar-film section includes Fandry.
4. Open Sairat, give it 5 stars, and open For You.
5. Verify Fandry is ranked near the top and Sairat is excluded.
6. Switch to Hindi, search for 3 Idiots and open the details page.
7. Try a language plus genre filter, random button, favorites and login/sign-up.
8. Show recommendation.py and explain TF-IDF, cosine similarity and ratings.

Evaluation here verifies functionality, not recommendation quality against a
held-out ratings benchmark. A larger rating dataset and Precision@K / Recall@K
evaluation are natural next steps.

## Credits and data-use notes

- Movie names, years, directors, cast and runtime are factual metadata drawn from
  each linked film reference (Wikipedia and IMDb). The short descriptions and
  genre/theme labels are original curated project annotations.
- Movie poster sources: Wikipedia film infobox images and TMDB CDN. Posters are
  third-party artwork; the included local cache is for local educational
  demonstration only. Do not redistribute artwork in a public repository without
  permission. The `.gitignore` excludes poster cache files.
- Local IMDb ratings and vote counts are from the official IMDb non-commercial
  rating dataset, snapshot dated **2026-12-26**. They are not live. Vote count is
  the popularity proxy. Information courtesy of IMDb (https://www.imdb.com).
  Used with permission under the limited personal and non-commercial data-use terms.
  Do not publish or redistribute the local ratings snapshot. See
  https://developer.imdb.com/non-commercial-datasets/ and
  https://help.imdb.com/article/imdb/general-information/can-i-use-imdb-data-in-my-software/G5JTRESSHJBBHTGX.
  If the snapshot is absent, the app still runs and personal rating recommendations
  work; IMDb scores and vote ranking are unavailable. For permitted local use,
  run `python tools/refresh_ratings.py` to regenerate scores from the official dataset.
- Background: [Starry night sky](https://commons.wikimedia.org/wiki/File:Starry_night_sky.jpg)
  by Eddie basler, [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).
  The original thumbnail is unchanged; a visual CSS overlay darkens it on screen.
- scikit-learn documentation:
  [TF-IDF](https://scikit-learn.org/stable/modules/generated/sklearn.feature_extraction.text.TfidfVectorizer.html)
  and [cosine similarity](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.pairwise.cosine_similarity.html).

For an internship submission, publish the **source code**, not the private
educational ZIP; see GITHUB_PUBLISHING.md. This project is a local demo, not a
commercial streaming service. It is not affiliated with IMDb or TMDB.

For deployment beyond localhost, add a production WSGI server, HTTPS, stable
SECRET_KEY, COOKIE_SECURE=1, rate limiting, email verification, password reset
and an appropriate privacy policy. Obtain authorization for public film metadata
and artwork, or use your own assets.
