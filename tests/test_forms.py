from datetime import date
from django.test import TestCase
from myapp.forms import AlbumForm, AlbumModelForm, RegisterForm
from .helpers import create_user, create_album


class FormTests(TestCase):
    def valid_album_data(self, **changes):
        data = {
            "title": "Album form test", "artist_name": "Form artist",
            "year": 2020, "genre_name": "Pop",
            "storage_type": "database", "file_format": "json",
        }
        data.update(changes)
        return data

    def test_album_form_accepts_valid_data_and_saves_relations(self):
        form = AlbumForm(data=self.valid_album_data())
        self.assertTrue(form.is_valid(), form.errors)
        album = form.save()
        self.assertEqual(album.artist.name, "Form artist")
        self.assertEqual(album.genre.name, "Pop")

    def test_album_form_rejects_year_below_minimum_and_future_year(self):
        for year in (1899, date.today().year + 1):
            form = AlbumForm(data=self.valid_album_data(year=year))
            self.assertFalse(form.is_valid())
            self.assertIn("year", form.errors)

    def test_album_form_rejects_missing_required_fields(self):
        data = self.valid_album_data()
        data["title"] = ""
        form = AlbumForm(data=data)
        self.assertFalse(form.is_valid())
        self.assertIn("title", form.errors)

    def test_album_model_form_edits_existing_album(self):
        user = create_user()
        album = create_album(user)
        form = AlbumModelForm(data={
            "title": "Changed title", "year": 2021,
            "artist_name": "Changed artist", "genre_name": "Jazz",
        }, instance=album)
        self.assertTrue(form.is_valid(), form.errors)
        updated = form.save()
        self.assertEqual(updated.title, "Changed title")
        self.assertEqual(updated.artist.name, "Changed artist")
        self.assertEqual(updated.genre.name, "Jazz")

    def test_registration_form_accepts_valid_data(self):
        form = RegisterForm(data={
            "username": "new_listener", "email": "listener@example.com",
            "password1": "S0methingVeryStrong!", "password2": "S0methingVeryStrong!",
        })
        self.assertTrue(form.is_valid(), form.errors)

    def test_registration_form_rejects_mismatched_passwords(self):
        form = RegisterForm(data={
            "username": "new_listener", "email": "listener@example.com",
            "password1": "S0methingVeryStrong!", "password2": "DifferentStrong!234",
        })
        self.assertFalse(form.is_valid())
        self.assertIn("password2", form.errors)

    def test_registration_form_rejects_invalid_email(self):
        form = RegisterForm(data={
            "username": "new_listener", "email": "not-an-email",
            "password1": "S0methingVeryStrong!", "password2": "S0methingVeryStrong!",
        })
        self.assertFalse(form.is_valid())
        self.assertIn("email", form.errors)
