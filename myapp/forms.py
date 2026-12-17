from datetime import date
from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from .models import Album, Artist, Genre

CURRENT_YEAR = date.today().year
REQUIRED_FIELDS = ("title", "artist", "year", "genre")


def validate_album(data):
    errors = {}
    if not isinstance(data, dict):
        return {"__all__": "Данные альбома должны быть объектом."}
    missing = set(REQUIRED_FIELDS) - set(data)
    extra = set(data) - set(REQUIRED_FIELDS)
    if missing:
        errors["__all__"] = "Отсутствуют поля: " + ", ".join(sorted(missing))
    if extra:
        errors["__all__"] = errors.get("__all__", "") + (" " if errors.get("__all__") else "") + "Лишние поля: " + ", ".join(sorted(extra))
    for field, label, limit in [("title", "Название альбома", 150), ("artist", "Исполнитель", 100), ("genre", "Жанр", 80)]:
        value = data.get(field)
        if not isinstance(value, str):
            errors[field] = f"Поле «{label}» должно быть текстом."
        elif not value.strip():
            errors[field] = f"Поле «{label}» не должно быть пустым."
        elif len(value) > limit:
            errors[field] = f"Поле «{label}»: максимум {limit} символов."
    year = data.get("year")
    if isinstance(year, bool) or not isinstance(year, int):
        errors["year"] = "Поле «Год выпуска» должно быть целым числом."
    elif not 1900 <= year <= CURRENT_YEAR:
        errors["year"] = f"Год выпуска должен быть от 1900 до {CURRENT_YEAR}."
    return errors


class RegisterForm(UserCreationForm):
    email = forms.EmailField(required=True, label="Электронная почта")
    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "email", "password1", "password2")


class AlbumForm(forms.ModelForm):
    storage_type = forms.ChoiceField(label="Сохранить также в", choices=[("database", "Базу данных"), ("file", "JSON/XML-файл")])
    file_format = forms.ChoiceField(label="Формат файла", choices=[("json", "JSON"), ("xml", "XML")], required=False)
    artist_name = forms.CharField(label="Исполнитель", max_length=100)
    genre_name = forms.CharField(label="Жанр", max_length=80)
    class Meta:
        model = Album
        fields = ("title", "artist_name", "year", "genre_name")
        labels = {"title": "Название альбома", "year": "Год выпуска"}
        widgets = {"year": forms.NumberInput(attrs={"min": 1900, "max": CURRENT_YEAR})}
    def clean_artist_name(self):
        value = self.cleaned_data["artist_name"].strip()
        if not value: raise forms.ValidationError("Укажите исполнителя.")
        return value
    def clean_genre_name(self):
        value = self.cleaned_data["genre_name"].strip()
        if not value: raise forms.ValidationError("Укажите жанр.")
        return value
    def clean_year(self):
        value = self.cleaned_data["year"]
        if not 1900 <= value <= CURRENT_YEAR: raise forms.ValidationError(f"Год должен быть от 1900 до {CURRENT_YEAR}.")
        return value
    def save(self, owner=None, commit=True):
        album = super().save(commit=False)
        album.artist, _ = Artist.objects.get_or_create(name=self.cleaned_data["artist_name"])
        album.genre, _ = Genre.objects.get_or_create(name=self.cleaned_data["genre_name"])
        album.owner = owner
        if commit: album.save()
        return album


class AlbumModelForm(forms.ModelForm):
    artist_name = forms.CharField(label="Исполнитель", max_length=100)
    genre_name = forms.CharField(label="Жанр", max_length=80)
    class Meta:
        model = Album
        fields = ("title", "year")
        labels = {"title": "Название альбома", "year": "Год выпуска"}
        widgets = {"year": forms.NumberInput(attrs={"min": 1900, "max": CURRENT_YEAR, "step": 1})}
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk:
            self.fields["artist_name"].initial = self.instance.artist.name
            self.fields["genre_name"].initial = self.instance.genre.name
    def clean_year(self):
        year = self.cleaned_data["year"]
        if not 1900 <= year <= CURRENT_YEAR: raise forms.ValidationError(f"Год должен быть от 1900 до {CURRENT_YEAR}.")
        return year
    def save(self, commit=True):
        album = super().save(commit=False)
        album.artist, _ = Artist.objects.get_or_create(name=self.cleaned_data["artist_name"].strip())
        album.genre, _ = Genre.objects.get_or_create(name=self.cleaned_data["genre_name"].strip())
        if commit: album.save()
        return album
