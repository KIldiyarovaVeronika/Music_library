
from datetime import date

from django import forms
from django.contrib import admin

from .models import Album, Artist, Genre


# Отдельная форма для добавления и редактирования альбомов
# в административной панели Django.
class AlbumAdminForm(forms.ModelForm):

    # Переопределяем поле года, чтобы задать допустимые границы:
    # минимальный год — 1900, максимальный — текущий год.
    year = forms.IntegerField(
        min_value=1900,
        max_value=date.today().year,
        initial=1900,
        widget=forms.NumberInput(
            attrs={
                "min": 1900,
                "max": date.today().year,
                "step": 1
            }
        )
    )

    class Meta:
        # Форма связана с моделью музыкального альбома.
        model = Album

        # В форме доступны все поля модели Album.
        fields = "__all__"

        # Настраиваем HTML-элемент для ввода года.
        widgets = {
            "year": forms.NumberInput(
                attrs={
                    "min": 1900,
                    "max": date.today().year,
                    "step": 1
                }
            )
        }

    # Дополнительная проверка года перед сохранением альбома.
    def clean_year(self):
        year = self.cleaned_data["year"]

        # Если год выходит за допустимые границы,
        # Django выдаёт ошибку и не сохраняет форму.
        if not 1900 <= year <= date.today().year:
            raise forms.ValidationError(
                f"Год должен быть от 1900 до {date.today().year}."
            )

        return year


# Регистрируем модель Album в административной панели.
# После этого администратор может управлять альбомами.
@admin.register(Album)
class AlbumAdmin(admin.ModelAdmin):

    # Используем созданную выше форму с дополнительной проверкой года.
    form = AlbumAdminForm

    # Столбцы, которые отображаются в списке альбомов.
    list_display = (
        "title",
        "artist",
        "year",
        "genre",
        "owner",
        "created_at",
        "updated_at"
    )

    # Поля, по которым можно фильтровать список альбомов.
    list_filter = ("year", "genre")

    # Поля, по которым работает поиск.
    # Двойное подчёркивание позволяет обращаться к полям связанных моделей.
    search_fields = (
        "title",
        "artist__name",
        "genre__name",
        "owner__username"
    )


# Регистрируем модель Artist в административной панели.
@admin.register(Artist)
class ArtistAdmin(admin.ModelAdmin):

    # Отображаем имя исполнителя и даты создания/изменения записи.
    list_display = ("name", "created_at", "updated_at")

    # Поиск исполнителей осуществляется по имени.
    search_fields = ("name",)


# Регистрируем модель Genre в административной панели.
@admin.register(Genre)
class GenreAdmin(admin.ModelAdmin):

    # Отображаем название жанра и даты создания/изменения записи.
    list_display = ("name", "created_at", "updated_at")

    # Поиск жанров осуществляется по названию.
    search_fields = ("name",)
