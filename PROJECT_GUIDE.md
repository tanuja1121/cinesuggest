# CineSuggest — Fresher-friendly project guide

## Internship requirement

> Build a simple recommendation system that suggests movies based on user
> ratings or genres. Implement collaborative filtering or content-based filtering.

CineSuggest fulfills the **content-based filtering** option. A movie's genres,
themes and director are the input features, and similar movies are the output.
Personal ratings further personalize the results.

## What each technology does

| Technology | Role |
| --- | --- |
| Python | Main language for server logic, model and data processing |
| Flask | Web framework; responds to pages and API requests |
| HTML + Jinja | Website page structure and templates populated by Python |
| CSS | Responsive Midnight Aurora design and frosted glass styling |
| JavaScript | Connects search, filters, favorites and ratings to Flask without refreshing the page |
| JSON | Stores curated movie records in a simple, editable file |
| scikit-learn | Creates TF-IDF numerical feature vectors and cosine similarities |
| SQLite | Saves accounts, favorites and personal ratings locally |
| Git + GitHub | Tracks source-code versions and showcases your internship work |

## Flow diagram

```
Movie metadata (movies.json)
         |
         v
   Feature text
 (genres + themes + director)
         |
         v
   TF-IDF vectorizer
         |
         v
 Cosine similarity matrix
         |
         +--> Search a film --> Similar movies
         |
         +--> Ratings / favorites --> Personalized For You
         |
         v
  Flask JSON routes --> JavaScript --> Movie cards
```

## Why content-based instead of collaborative?

Collaborative filtering uses behavior from multiple users: for example, users
who rated film A highly also rated film B highly. This requires a sufficient
user–movie interaction dataset. A new internship prototype does not have this
data. Content-based filtering works with a catalog and can recommend films
immediately; it also supports explainable matching. Its tradeoff is that it
tends to favor similar content and can miss unexpected recommendations.

## A simple algorithm example

Sairat and Fandry share drama, romance, rural themes, social discrimination
and director Nagraj Manjule. Their feature vectors are consequently similar.
An unrelated science-fiction film shares fewer features, so it may rank lower.
The precise similarity is computed by Python; it is not a hard-coded list.

If a user rates Sairat 5/5, the For You page considers films with similar
features. If a user gives it 1/5, those features have a negative preference
weight. Favorites contribute positive preference if a film is unrated.

## Interview / viva questions

**Q: Which algorithm have you used?**
I implemented a content-based recommendation system using TF-IDF feature extraction
and cosine similarity. I also added explicit preference-based personalization.

**Q: What is TF-IDF?**
Term Frequency–Inverse Document Frequency converts text into numerical vectors.
It reflects how important a term is in a document relative to the full collection.
Here, a document represents a movie's genres, keywords and director.

**Q: Why cosine similarity?**
It compares the direction of two numerical vectors, allowing me to rank films by
the similarity of their content features. It returns a similarity score, not
a probability or an accuracy measurement.

**Q: What is your dataset?**
A curated catalog of 101 films: 32 Hindi, 36 Marathi and 33 English. The
movie metadata and source links live in a JSON file. Public movie rating
snapshots are separate from the core code. Ratings entered by users are saved
in sessions or SQLite.

**Q: How is this AI?**
It uses a classical information-retrieval/machine-learning technique to extract
features and rank movies automatically. I do not claim to have trained a neural
network or built a generative AI model.

**Q: What happens when a new user arrives?**
The app provides a starting set of popular films and genre/mood filters.
Personal recommendations adapt after a user rates or saves films.

**Q: How are passwords stored?**
Flask uses Werkzeug password hashing; the actual plaintext password is not saved.
Sessions and a CSRF token protect state-changing requests. This is still a local
demo; a public deployment needs more security measures.

**Q: How did you test the project?**
Automated Flask tests validate the catalog, routes, search, language filtering,
pagination, sorting, recommendations, rating endpoints, CSRF and account
persistence. Browser tests check responsive layout and interactive workflows.
No benchmark of prediction accuracy has been performed.

**Q: What can be improved?**
Add a licensed large dataset, collect user–movie interactions, compare collaborative
filtering against this content approach, use Precision@K/Recall@K on appropriate
test data, create a production-ready deployment and support native scripts in search.

## Resume description

**CineSuggest | Python, Flask, scikit-learn, SQLite, HTML, CSS, JavaScript**

Developed a multilingual movie recommendation website using TF-IDF and cosine
similarity across 101 Hindi, Marathi and English movies. Implemented star-rating
personalization, language/genre filtering, explainable similar titles, authentication,
favorites and a responsive frontend. Tested core endpoints and user flows.

Before submitting, run and understand each feature yourself. Make sure you can explain
the code and describe which parts you implemented or customized.
