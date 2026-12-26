from django.contrib.auth.models import User
from django.db import connection
from django.test import TestCase
from django.urls import reverse
from .helpers import create_user, create_album
from myapp.models import Album


class ViewTests(TestCase):
    def setUp(self):
        self.user = create_user()
        self.other = create_user("other_listener")
        self.album = create_album(self.user)

    def test_public_pages_are_available_to_guest(self):
        for name in ("index", "search_albums", "register", "login"):
            response = self.client.get(reverse(name))
            self.assertEqual(response.status_code, 200, name)

    def test_guest_is_redirected_from_edit_and_delete(self):
        edit = self.client.get(reverse("edit_album", args=[self.album.pk]))
        delete = self.client.post(reverse("delete_album", args=[self.album.pk]))
        self.assertEqual(edit.status_code, 302)
        self.assertIn(reverse("login"), edit.url)
        self.assertEqual(delete.status_code, 302)

    def test_index_post_as_guest_redirects_to_login(self):
        response = self.client.post(reverse("index"), {"save_album": "1"})
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("login"), response.url)

    def test_authenticated_user_can_create_album(self):
        self.client.force_login(self.user)
        response = self.client.post(reverse("index"), {
            "save_album": "1", "title": "New album", "artist_name": "New artist",
            "year": 2022, "genre_name": "Indie", "storage_type": "database",
            "file_format": "json",
        })
        self.assertEqual(response.status_code, 200)
        self.assertTrue(Album.objects.filter(title="New album", owner=self.user).exists())

    def test_user_can_edit_own_album(self):
        self.client.force_login(self.user)
        response = self.client.post(reverse("edit_album", args=[self.album.pk]), {
            "title": "Edited album", "year": 2021,
            "artist_name": self.album.artist.name, "genre_name": self.album.genre.name,
        })
        self.assertRedirects(response, reverse("index"))
        self.album.refresh_from_db()
        self.assertEqual(self.album.title, "Edited album")

    def test_user_cannot_edit_another_users_album(self):
        self.client.force_login(self.other)
        response = self.client.get(reverse("edit_album", args=[self.album.pk]))
        self.assertEqual(response.status_code, 403)

    def test_user_can_delete_own_album_with_post(self):
        self.client.force_login(self.user)
        response = self.client.post(reverse("delete_album", args=[self.album.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Album.objects.filter(pk=self.album.pk).exists())
        self.assertTrue(response.json()["success"])

    def test_get_request_cannot_delete_album(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse("delete_album", args=[self.album.pk]))
        self.assertEqual(response.status_code, 405)
        self.assertTrue(Album.objects.filter(pk=self.album.pk).exists())

    def test_register_creates_user_logs_in_and_redirects(self):
        response = self.client.post(reverse("register"), {
            "username": "registered", "email": "registered@example.com",
            "password1": "S0methingVeryStrong!", "password2": "S0methingVeryStrong!",
        })
        self.assertRedirects(response, reverse("index"))
        registered = User.objects.get(username="registered")
        self.assertEqual(int(self.client.session["_auth_user_id"]), registered.pk)

    def test_nonexistent_album_returns_404(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse("edit_album", args=[999999]))
        self.assertEqual(response.status_code, 404)

    def test_user_sees_only_own_albums_and_admin_sees_all(self):
        create_album(self.other, title="Other album", artist_name="Other artist")
        self.client.force_login(self.user)
        response = self.client.get(reverse("index"))
        self.assertContains(response, "Test album")
        self.assertNotContains(response, "Other album")
        admin = create_user("site_admin", is_staff=True, is_superuser=True)
        self.client.force_login(admin)
        response = self.client.get(reverse("index"))
        self.assertContains(response, "Other album")

    def test_logout_ends_user_session(self):
        self.client.force_login(self.user)
        response = self.client.post(reverse("logout"))
        self.assertEqual(response.status_code, 302)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_invalid_edit_does_not_change_album(self):
        self.client.force_login(self.user)
        response = self.client.post(reverse("edit_album", args=[self.album.pk]), {
            "title": "Should not save", "year": 1800,
            "artist_name": self.album.artist.name, "genre_name": self.album.genre.name,
        })
        self.assertEqual(response.status_code, 200)
        self.album.refresh_from_db()
        self.assertEqual(self.album.title, "Test album")

    def test_login_accepts_correct_credentials(self):
        response = self.client.post(reverse("login"), {
            "username": self.user.username, "password": "StrongPass!234",
        })
        self.assertEqual(response.status_code, 302)

    def test_catalog_query_count_does_not_grow_with_album_count(self):
        from django.test.utils import CaptureQueriesContext
        for number in range(20):
            create_album(self.user, title=f"Album {number}",
                         artist_name=f"Artist {number}", genre_name="Query genre")
        self.client.force_login(self.user)
        with CaptureQueriesContext(connection) as captured:
            response = self.client.get(reverse("index"))
        self.assertEqual(response.status_code, 200)
        # Каталог использует select_related для исполнителя и жанра;
        # число запросов не должно становиться пропорциональным числу альбомов.
        self.assertLessEqual(len(captured), 10)

    def test_admin_can_open_admin_site_but_regular_user_cannot(self):
        self.client.force_login(self.user)
        self.assertEqual(self.client.get("/admin/").status_code, 302)
        admin = create_user("superuser", is_staff=True, is_superuser=True)
        self.client.force_login(admin)
        self.assertEqual(self.client.get("/admin/").status_code, 200)
