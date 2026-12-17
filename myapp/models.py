from django.conf import settings
from django.db import models
from django.core.validators import MinValueValidator

class TimeStampedModel(models.Model):
    """Общие даты создания и последнего изменения записи."""
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Создано")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Обновлено")

    class Meta:
        abstract = True


class Artist(TimeStampedModel):
    name = models.CharField(max_length=100, unique=True, verbose_name="Исполнитель")
    description = models.TextField(blank=True, verbose_name="Описание")

    class Meta:
        ordering = ["name"]
        verbose_name = "Исполнитель"
        verbose_name_plural = "Исполнители"

    def __str__(self):
        return self.name


class Genre(TimeStampedModel):
    name = models.CharField(max_length=80, unique=True, verbose_name="Жанр")

    class Meta:
        ordering = ["name"]
        verbose_name = "Жанр"
        verbose_name_plural = "Жанры"

    def __str__(self):
        return self.name


class Album(TimeStampedModel):
    title = models.CharField(max_length=150, verbose_name="Название альбома")
    artist = models.ForeignKey(Artist, on_delete=models.PROTECT, related_name="albums", verbose_name="Исполнитель")
    year = models.PositiveIntegerField(validators=[MinValueValidator(1900)], verbose_name="Год выпуска")
    genre = models.ForeignKey(Genre, on_delete=models.PROTECT, related_name="albums", verbose_name="Жанр")
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="albums", verbose_name="Владелец")

    class Meta:
        ordering = ["title", "artist__name"]
        verbose_name = "Музыкальный альбом"
        verbose_name_plural = "Музыкальные альбомы"
        constraints = [models.UniqueConstraint(
        fields=["title", "artist", "year", "genre"],
        name="unique_album"),models.CheckConstraint(
        condition=models.Q(year__gte=1900),
        name="album_year_gte_1900"),]

    def __str__(self):
        return f"{self.title} — {self.artist.name}"
