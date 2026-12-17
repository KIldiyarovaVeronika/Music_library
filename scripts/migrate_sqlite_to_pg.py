"""Переносит старые записи альбомов из SQLite в текущую PostgreSQL-БД.

Перед запуском сначала выполните миграции Django. Скрипт переносит только
таблицу старого каталога альбомов; пользователей и служебные таблицы Django
он не копирует.
"""
import os
import sqlite3
from pathlib import Path

import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "myproject.settings")
django.setup()

from django.db import transaction
from myapp.models import Album, Artist, Genre

sqlite_path = Path(os.environ.get("SQLITE_PATH", "db.sqlite3"))
if not sqlite_path.exists():
    raise SystemExit(f"Файл SQLite не найден: {sqlite_path}")

connection = sqlite3.connect(sqlite_path)
connection.row_factory = sqlite3.Row
try:
    rows = connection.execute("SELECT title, artist, year, genre FROM myapp_album").fetchall()
except sqlite3.OperationalError as exc:
    raise SystemExit("В SQLite не найдена старая таблица myapp_album.") from exc

created = 0
with transaction.atomic():
    for row in rows:
        artist, _ = Artist.objects.get_or_create(name=row["artist"])
        genre, _ = Genre.objects.get_or_create(name=row["genre"])
        _, was_created = Album.objects.get_or_create(
            title=row["title"], artist=artist, year=row["year"], genre=genre,
            defaults={"owner": None},
        )
        created += int(was_created)

connection.close()
print(f"Перенос завершён. Добавлено альбомов: {created}; прочитано строк: {len(rows)}.")
