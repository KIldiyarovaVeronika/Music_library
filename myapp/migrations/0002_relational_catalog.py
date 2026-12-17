from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion
import django.utils.timezone


def move_text_fields_to_relations(apps, schema_editor):
    Album = apps.get_model("myapp", "Album")
    Artist = apps.get_model("myapp", "Artist")
    Genre = apps.get_model("myapp", "Genre")
    for album in Album.objects.all().iterator():
        artist, _ = Artist.objects.get_or_create(name=album.artist_name)
        genre, _ = Genre.objects.get_or_create(name=album.genre_name)
        album.artist_new_id = artist.pk
        album.genre_new_id = genre.pk
        album.save(update_fields=["artist_new", "genre_new"])


class Migration(migrations.Migration):
    dependencies = [("myapp", "0001_initial"), migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations = [
        migrations.RenameField(model_name="album", old_name="artist", new_name="artist_name"),
        migrations.RenameField(model_name="album", old_name="genre", new_name="genre_name"),
        migrations.RemoveConstraint(model_name="album", name="unique_album"),
        migrations.CreateModel(name="Artist", fields=[("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")), ("created_at", models.DateTimeField(auto_now_add=True, verbose_name="Создано")), ("updated_at", models.DateTimeField(auto_now=True, verbose_name="Обновлено")), ("name", models.CharField(max_length=100, unique=True, verbose_name="Исполнитель")), ("description", models.TextField(blank=True, verbose_name="Описание"))], options={"ordering": ["name"], "verbose_name": "Исполнитель", "verbose_name_plural": "Исполнители"}),
        migrations.CreateModel(name="Genre", fields=[("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")), ("created_at", models.DateTimeField(auto_now_add=True, verbose_name="Создано")), ("updated_at", models.DateTimeField(auto_now=True, verbose_name="Обновлено")), ("name", models.CharField(max_length=80, unique=True, verbose_name="Жанр"))], options={"ordering": ["name"], "verbose_name": "Жанр", "verbose_name_plural": "Жанры"}),
        migrations.AddField(model_name="album", name="created_at", field=models.DateTimeField(auto_now_add=True, default=django.utils.timezone.now, verbose_name="Создано"), preserve_default=False),
        migrations.AddField(model_name="album", name="updated_at", field=models.DateTimeField(auto_now=True, default=django.utils.timezone.now, verbose_name="Обновлено"), preserve_default=False),
        migrations.AddField(model_name="album", name="owner", field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="albums", to=settings.AUTH_USER_MODEL, verbose_name="Владелец")),
        migrations.AddField(model_name="album", name="artist_new", field=models.ForeignKey(null=True, on_delete=django.db.models.deletion.PROTECT, related_name="+", to="myapp.artist", verbose_name="Исполнитель")),
        migrations.AddField(model_name="album", name="genre_new", field=models.ForeignKey(null=True, on_delete=django.db.models.deletion.PROTECT, related_name="+", to="myapp.genre", verbose_name="Жанр")),
        migrations.RunPython(move_text_fields_to_relations, migrations.RunPython.noop),
        migrations.RemoveField(model_name="album", name="artist_name"), migrations.RemoveField(model_name="album", name="genre_name"),
        migrations.RenameField(model_name="album", old_name="artist_new", new_name="artist"), migrations.RenameField(model_name="album", old_name="genre_new", new_name="genre"),
        migrations.AlterField(model_name="album", name="artist", field=models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="albums", to="myapp.artist", verbose_name="Исполнитель")),
        migrations.AlterField(model_name="album", name="genre", field=models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="albums", to="myapp.genre", verbose_name="Жанр")),
        migrations.AddConstraint(model_name="album", constraint=models.UniqueConstraint(fields=("title", "artist", "year", "genre"), name="unique_album")),
    ]
