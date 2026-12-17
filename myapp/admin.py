
from datetime import date
from django import forms
from django.contrib import admin
from .models import Album, Artist, Genre


class AlbumAdminForm(forms.ModelForm):
    year = forms.IntegerField(
        min_value=1900,
        max_value=date.today().year,
        initial=1900,
        widget=forms.NumberInput(attrs={"min": 1900, "max": date.today().year, "step": 1}))
    class Meta:
        model = Album
        fields = "__all__"
        widgets = {
            "year": forms.NumberInput(attrs={
                "min": 1900,
                "max": date.today().year,
                "step": 1
            })
        }

    def clean_year(self):
        year = self.cleaned_data["year"]
        if not 1900 <= year <= date.today().year:
            raise forms.ValidationError(
                f"Год должен быть от 1900 до {date.today().year}."
            )
        return year


@admin.register(Album)
class AlbumAdmin(admin.ModelAdmin):
    form = AlbumAdminForm
    list_display = ("title", "artist", "year", "genre", "owner", "created_at", "updated_at")
    list_filter = ("year", "genre")
    search_fields = ("title", "artist__name", "genre__name", "owner__username")


@admin.register(Artist)
class ArtistAdmin(admin.ModelAdmin):
    list_display = ("name", "created_at", "updated_at")
    search_fields = ("name",)


@admin.register(Genre)
class GenreAdmin(admin.ModelAdmin):
    list_display = ("name", "created_at", "updated_at")
    search_fields = ("name",)
