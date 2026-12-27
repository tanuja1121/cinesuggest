import os
import tempfile
import unittest
from collections import Counter
from app import app, init_db
from recommendation import MOVIES, MOVIE_INDEX, feature_matrix, similarity_matrix, recommend, personalized


class WebsiteTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        app.config.update(TESTING=True, DATABASE=os.path.join(self.directory.name, "test.db"))
        with app.app_context():
            init_db()
        self.client = app.test_client()

    def tearDown(self):
        self.directory.cleanup()

    def csrf(self):
        self.client.get("/")
        with self.client.session_transaction() as session:
            return session["_csrf"]

    def test_catalog(self):
        self.assertEqual(len(MOVIES), 101)
        self.assertEqual(Counter(m["language"] for m in MOVIES), {"Hindi":32,"Marathi":36,"English":33})
        self.assertEqual(len(MOVIE_INDEX), len(MOVIES))
        self.assertEqual(feature_matrix.shape[0], len(MOVIES))
        self.assertEqual(similarity_matrix.shape, (len(MOVIES), len(MOVIES)))

    def test_routes(self):
        for path in ("/", "/explore", "/genres", "/for-you", "/favorites", "/about", "/movie/interstellar", "/movie/sairat", "/login", "/signup"):
            self.assertEqual(self.client.get(path).status_code, 200)
        self.assertEqual(self.client.get("/movie/unknown").status_code, 404)

    def test_clean_urls_and_referrer_policy(self):
        response = self.client.get("/?utm_source=referral-test&utm_medium=link")
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.headers["Location"], "/")
        response = self.client.get("/genres?genre=Comedy&language=Hindi&utm_source=referral-test")
        self.assertEqual(response.headers["Location"], "/genres?genre=Comedy&language=Hindi")
        self.assertEqual(self.client.get("/").headers["Referrer-Policy"], "no-referrer")

    def test_branding_and_external_references(self):
        home = self.client.get("/")
        self.assertIn(b"CineSuggest", home.data)
        self.assertIn(b"watch tonight?", home.data)
        detail = self.client.get("/movie/sairat")
        self.assertIn(b"External references", detail.data)
        self.assertIn(b"IMDb details", detail.data)
        self.assertIn(b"Wikipedia film page", detail.data)
        self.assertIn(b'rel="noopener noreferrer"', detail.data)
        english = self.client.get("/movie/interstellar")
        self.assertIn(b"IMDb details", english.data)
        self.assertNotIn(b"Wikipedia film page", english.data)
        self.assertNotIn(b"Movie information source", english.data)

    def test_search_and_recommendations(self):
        result = self.client.get("/api/movies?q=sairat").json
        self.assertEqual(result["total"], 1)
        self.assertEqual(result["movies"][0]["id"], "sairat")
        self.assertTrue(result["suggestions"])
        self.assertEqual(result["suggestions"][0]["id"], "fandry")
        self.assertNotIn("sairat", [m["id"] for m in result["suggestions"]])
        self.assertIn("similarity", result["suggestions"][0])
        self.assertTrue(all(0 < m["similarity"] <= 100 for m in result["suggestions"]))
        self.assertEqual(self.client.get("/api/movies?q=impossiblemovie").json["movies"], [])

    def test_language_filter_and_pagination(self):
        result = self.client.get("/api/movies?language=Marathi").json
        self.assertEqual(result["total"],36)
        self.assertEqual(len(result["movies"]),16)
        self.assertTrue(result["has_more"])
        self.assertTrue(all(m["language"]=="Marathi" for m in result["movies"]))
        second = self.client.get("/api/movies?language=Marathi&offset=16").json
        self.assertFalse(set(m["id"] for m in result["movies"]) & set(m["id"] for m in second["movies"]))
        last = self.client.get("/api/movies?language=Marathi&offset=32").json
        self.assertEqual(len(last["movies"]),4)
        self.assertFalse(last["has_more"])

    def test_balanced_home(self):
        result = self.client.get("/api/movies?balanced=1").json
        self.assertEqual({m["language"] for m in result["movies"][:3]}, {"Hindi","Marathi","English"})

    def test_filters_random_sort(self):
        result = self.client.get("/api/movies?language=Hindi&genre=Horror").json
        self.assertTrue(result["movies"])
        self.assertTrue(all("Horror" in m["genres"] and m["language"]=="Hindi" for m in result["movies"]))
        result = self.client.get("/api/movies?language=English&sort=newest").json["movies"]
        self.assertEqual([m["year"] for m in result], sorted((m["year"] for m in result), reverse=True))
        self.assertEqual(self.client.get("/api/random?language=Marathi").json["movie"]["language"],"Marathi")
        result = self.client.get("/api/movies?mood=Feel-good").json["movies"]
        self.assertTrue(all(set(m["genres"]) & {"Comedy","Family","Animation"} for m in result))

    def test_personal_recommendations(self):
        recommended, active = personalized({"sairat":5}, [])
        self.assertTrue(active)
        self.assertEqual(recommended[0]["id"],"fandry")
        self.assertNotIn("sairat",[m["id"] for m in recommended])
        self.assertIn("Because you liked Sairat",recommended[0]["reason"])
        negative, _ = personalized({"sairat":1}, [])
        self.assertNotEqual(negative[0]["id"],"fandry")

    def test_rating_endpoint_and_guest_login(self):
        self.assertEqual(self.client.post("/api/ratings/sairat",json={"stars":5}).status_code,400)
        token = self.csrf()
        headers={"X-CSRF-Token":token}
        self.assertEqual(self.client.post("/api/ratings/sairat",json={"stars":6},headers=headers).status_code,400)
        self.assertEqual(self.client.post("/api/ratings/sairat",json={"stars":5},headers=headers).json["stars"],5)
        self.assertTrue(self.client.post("/api/favorites/dangal",headers=headers).json["saved"])
        result=self.client.get("/api/movies?personal=1").json
        self.assertTrue(result["personalized"])
        self.assertNotIn("sairat",[m["id"] for m in result["movies"]])
        response=self.client.post("/signup",data={"csrf_token":token,"name":"Test","email":"test@example.com","password":"password123"})
        self.assertEqual(response.status_code,302)
        self.client.post("/logout",data={"csrf_token":self.csrf()})
        response=self.client.post("/login",data={"csrf_token":self.csrf(),"email":"test@example.com","password":"password123"})
        self.assertEqual(response.status_code,302)
        self.assertEqual(self.client.get("/api/movies").json["user_ratings"]["sairat"],5)
        self.assertEqual(self.client.get("/api/movies?favorites=1").json["movies"][0]["id"],"dangal")
        headers={"X-CSRF-Token":self.csrf()}
        self.assertEqual(self.client.post("/api/ratings/sairat",json={"stars":0},headers=headers).json["stars"],0)
        self.assertFalse(self.client.get("/api/movies").json["user_ratings"])
        self.assertFalse(self.client.post("/api/favorites/dangal",headers=headers).json["saved"])

if __name__ == "__main__":
    unittest.main()
