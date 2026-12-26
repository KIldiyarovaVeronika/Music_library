from django.contrib.auth.models import User
from myapp.models import Album, Artist, Genre


def create_user(username="listener", password="StrongPass!234", **kwargs):
    return User.objects.create_user(username=username, password=password, **kwargs)


def create_album(owner=None, title="Test album", artist_name="Test artist",
                 genre_name="Rock", year=2020):
    artist, _ = Artist.objects.get_or_create(name=artist_name)
    genre, _ = Genre.objects.get_or_create(name=genre_name)
    return Album.objects.create(
        title=title, artist=artist, genre=genre, year=year, owner=owner
    )
