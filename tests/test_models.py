from datetime import timedelta
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.utils import timezone
from myapp.models import Album, Artist, Genre, TimeStampedModel
from .helpers import create_user, create_album


class ModelTests(TestCase):
    def setUp(self):
        self.user = create_user()
        self.artist = Artist.objects.create(name="Nirvana")
        self.genre = Genre.objects.create(name="Grunge")

    def test_all_concrete_models_are_saved(self):
        album = Album.objects.create(
            title="Nevermind", artist=self.artist, genre=self.genre,
            year=1991, owner=self.user
        )
        self.assertEqual(Artist.objects.count(), 1)
        self.assertEqual(Genre.objects.count(), 1)
        self.assertEqual(Album.objects.get(pk=album.pk).title, "Nevermind")
        self.assertTrue(TimeStampedModel._meta.abstract)

    def test_foreign_key_relationships(self):
        album = create_album(self.user, "In Utero", "Nirvana", "Grunge", 1993)
        self.assertEqual(album.artist, self.artist)
        self.assertEqual(album.genre, self.genre)
        self.assertEqual(album.owner, self.user)
        self.assertIn(album, self.artist.albums.all())
        self.assertIn(album, self.genre.albums.all())

    def test_timestamps_are_created_and_updated_automatically(self):
        album = create_album(self.user)
        created = album.created_at
        updated = album.updated_at
        self.assertIsNotNone(created)
        self.assertIsNotNone(updated)
        self.assertLessEqual(created, timezone.now())
        album.title = "Updated album"
        album.save()
        album.refresh_from_db()
        self.assertEqual(album.created_at, created)
        self.assertGreaterEqual(album.updated_at, updated)

    def test_artist_and_genre_names_are_unique(self):
        with self.assertRaises(ValidationError):
            Artist(name="Nirvana").full_clean()
        with self.assertRaises(ValidationError):
            Genre(name="Grunge").full_clean()

    def test_duplicate_album_is_rejected_by_database_constraint(self):
        create_album(self.user, "Nevermind", "Nirvana", "Grunge", 1991)
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                create_album(self.user, "Nevermind", "Nirvana", "Grunge", 1991)

    def test_year_must_be_at_least_1900(self):
        album = Album(title="Invalid", artist=self.artist, genre=self.genre,
                      year=1899, owner=self.user)
        with self.assertRaises(ValidationError):
            album.full_clean()

    def test_protect_prevents_deleting_related_artist_and_genre(self):
        create_album(self.user, "Nevermind", "Nirvana", "Grunge", 1991)
        from django.db.models import ProtectedError
        with self.assertRaises(ProtectedError):
            self.artist.delete()
        with self.assertRaises(ProtectedError):
            self.genre.delete()

    def test_deleting_owner_keeps_album_and_clears_owner(self):
        album = create_album(self.user)
        self.user.delete()
        album.refresh_from_db()
        self.assertIsNone(album.owner)
