
from django.conf import settings
from django.db import models
from django.core.validators import MinValueValidator


# Абстрактная модель с общими полями дат.
# От неё наследуются остальные модели, поэтому эти поля
# автоматически добавляются в таблицы исполнителей, жанров и альбомов.
class TimeStampedModel(models.Model):
    # Дата и время создания записи.
    # auto_now_add=True означает, что значение устанавливается один раз при создании.
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Создано"
    )

    # Дата и время последнего изменения записи.
    # auto_now=True автоматически обновляет значение при каждом сохранении.
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name="Обновлено"
    )

    class Meta:
        # abstract=True означает, что отдельная таблица для этой модели
        # в базе данных не создаётся.
        abstract = True


# Модель исполнителя. Для неё Django создаёт отдельную таблицу Artist.
class Artist(TimeStampedModel):
    # Название исполнителя.
    # unique=True запрещает добавлять двух исполнителей с одинаковым именем.
    name = models.CharField(
        max_length=100,
        unique=True,
        verbose_name="Исполнитель"
    )

    # Описание исполнителя. blank=True разрешает оставить поле пустым.
    description = models.TextField(
        blank=True,
        verbose_name="Описание"
    )

    class Meta:
        # Сортировка исполнителей по имени.
        ordering = ["name"]

        # Названия модели в административной панели Django.
        verbose_name = "Исполнитель"
        verbose_name_plural = "Исполнители"

    # Определяет, как объект исполнителя будет отображаться в виде строки.
    def __str__(self):
        return self.name


# Модель музыкального жанра.
class Genre(TimeStampedModel):
    # Название жанра. Уникальность не позволяет создавать дубликаты.
    name = models.CharField(
        max_length=80,
        unique=True,
        verbose_name="Жанр"
    )

    class Meta:
        # Сортировка жанров по названию.
        ordering = ["name"]

        verbose_name = "Жанр"
        verbose_name_plural = "Жанры"

    # При отображении объекта возвращается название жанра.
    def __str__(self):
        return self.name


# Основная модель проекта — музыкальный альбом.
class Album(TimeStampedModel):
    # Название альбома.
    title = models.CharField(
        max_length=150,
        verbose_name="Название альбома"
    )

    # Связь альбома с исполнителем.
    # ForeignKey означает связь «многие к одному»:
    # у одного исполнителя может быть несколько альбомов.
    artist = models.ForeignKey(
        Artist,
        on_delete=models.PROTECT,
        related_name="albums",
        verbose_name="Исполнитель"
    )

    # Год выпуска альбома.
    # PositiveIntegerField хранит положительное целое число.
    # MinValueValidator запрещает вводить значения меньше 1900.
    year = models.PositiveIntegerField(
        validators=[MinValueValidator(1900)],
        verbose_name="Год выпуска"
    )

    # Связь альбома с жанром.
    # Один жанр может быть указан у нескольких альбомов.
    genre = models.ForeignKey(
        Genre,
        on_delete=models.PROTECT,
        related_name="albums",
        verbose_name="Жанр"
    )

    # Связь альбома с пользователем, который его добавил.
    # settings.AUTH_USER_MODEL указывает на модель пользователей Django.
    # SET_NULL означает, что при удалении пользователя альбом останется,
    # но поле владельца станет пустым.
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="albums",
        verbose_name="Владелец"
    )

    class Meta:
        # Сначала альбомы сортируются по названию,
        # затем по имени исполнителя.
        ordering = ["title", "artist__name"]

        verbose_name = "Музыкальный альбом"
        verbose_name_plural = "Музыкальные альбомы"

        # Дополнительные ограничения на уровне базы данных.
        constraints = [
            # Запрещает создавать одинаковые альбомы
            # с совпадающими названием, исполнителем, годом и жанром.
            models.UniqueConstraint(
                fields=["title", "artist", "year", "genre"],
                name="unique_album"
            ),

            # Дополнительно запрещает сохранять год меньше 1900.
            # Это ограничение проверяется самой базой данных.
            models.CheckConstraint(
                condition=models.Q(year__gte=1900),
                name="album_year_gte_1900"
            ),
        ]

    # При отображении альбома возвращается его название и исполнитель.
    def __str__(self):
        return f"{self.title} — {self.artist.name}"
