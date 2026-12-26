from django.test import TestCase
from django.urls import reverse
from .helpers import create_user, create_album


class SearchTests(TestCase):
    def setUp(self):
        self.user = create_user()
        self.other = create_user("other")
        create_album(self.user, "Blue Train", "John Coltrane", "Jazz", 1957)
        create_album(self.other, "Blue Album", "Weezer", "Rock", 1994)

    def test_search_finds_by_title_artist_and_genre(self):
        for query, expected in (("Blue Train", "Blue Train"),
                                ("coltrane", "Blue Train"),
                                ("jazz", "Blue Train")):
            response = self.client.get(reverse("search_albums"), {"q": query})
            self.assertEqual(response.status_code, 200)
            self.assertIn(expected, [item["title"] for item in response.json()["albums"]])

    def test_search_is_case_insensitive(self):
        response = self.client.get(reverse("search_albums"), {"q": "BLUE TRAIN"})
        self.assertEqual(len(response.json()["albums"]), 1)

    def test_regular_user_search_is_limited_to_own_albums(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse("search_albums"), {"q": "Blue"})
        titles = [item["title"] for item in response.json()["albums"]]
        self.assertEqual(titles, ["Blue Train"])

    def test_sql_injection_like_search_is_treated_as_plain_text(self):
        response = self.client.get(reverse("search_albums"), {"q": "' OR 1=1 --"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["albums"], [])
