import json
import uuid
import xml.etree.ElementTree as ET
from pathlib import Path
from openpyxl import Workbook
from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required, user_passes_test
from django.http import JsonResponse, HttpResponse, HttpResponseForbidden
from django.shortcuts import render, get_object_or_404, redirect
from django.views.decorators.http import require_POST
from .forms import AlbumForm, AlbumModelForm, RegisterForm, validate_album, REQUIRED_FIELDS
from .models import Album, Artist, Genre

DATA_DIR = Path(settings.MEDIA_ROOT) / "album_files"
DATA_DIR.mkdir(parents=True, exist_ok=True)


def parse_file(path):
    if path.suffix.lower() == ".json":
        try:
            with path.open("r", encoding="utf-8") as file: data = json.load(file)
        except (json.JSONDecodeError, UnicodeError) as exc: raise ValueError("Файл содержит ошибку JSON или имеет неверную кодировку UTF-8.") from exc
    elif path.suffix.lower() == ".xml":
        try: root = ET.parse(path).getroot()
        except ET.ParseError as exc: raise ValueError("Файл содержит ошибку XML.") from exc
        if root.tag != "album": raise ValueError("Корневой элемент XML должен называться album.")
        data = {}
        for field in REQUIRED_FIELDS:
            element = root.find(field)
            if element is None or element.text is None: raise ValueError(f"Отсутствует поле «{field}» в XML-файле.")
            data[field] = element.text
        try: data["year"] = int(data["year"])
        except ValueError as exc: raise ValueError("Год выпуска должен быть целым числом.") from exc
    else: raise ValueError("Поддерживаются только JSON и XML.")
    errors = validate_album(data)
    if errors: raise ValueError(" ".join(errors.values()))
    return data


def save_album_file(data, file_format):
    filename = f"{uuid.uuid4().hex}.{file_format}"
    path = DATA_DIR / filename
    if file_format == "json":
        with path.open("w", encoding="utf-8") as file: json.dump(data, file, ensure_ascii=False, indent=4)
    else:
        root = ET.Element("album")
        for key in REQUIRED_FIELDS: ET.SubElement(root, key).text = str(data[key])
        tree = ET.ElementTree(root); ET.indent(tree, space="    "); tree.write(path, encoding="utf-8", xml_declaration=True)
    return filename


def index(request):
    form = AlbumForm()
    message = error = ""
    checked_files = {}
    if request.method == "POST" and "save_album" in request.POST:
        if not request.user.is_authenticated: return redirect("login")
        form = AlbumForm(request.POST)
        if form.is_valid():
            data = {"title": form.cleaned_data["title"].strip(), "artist": form.cleaned_data["artist_name"], "year": form.cleaned_data["year"], "genre": form.cleaned_data["genre_name"]}
            if form.cleaned_data["storage_type"] == "database":
                artist, _ = Artist.objects.get_or_create(name=data["artist"])
                genre, _ = Genre.objects.get_or_create(name=data["genre"])
                duplicate = Album.objects.filter(title=data["title"], artist=artist, year=data["year"], genre=genre).exists()
                if duplicate: error = "Такой альбом уже существует в базе данных."
                else:
                    Album.objects.create(title=data["title"], artist=artist, year=data["year"], genre=genre, owner=request.user)
                    message = "Альбом успешно добавлен в базу данных."
            else:
                save_album_file(data, form.cleaned_data["file_format"])
                message = "Альбом успешно сохранён в файл."
            if not error: form = AlbumForm()
    elif request.method == "POST" and "upload_file" in request.POST:
        if not request.user.is_authenticated: return redirect("login")
        uploaded = request.FILES.get("data_file")
        if not uploaded: error = "Выберите файл для загрузки."
        elif uploaded.size > 2 * 1024 * 1024: error = "Размер файла не должен превышать 2 МБ."
        else:
            extension = Path(uploaded.name).suffix.lower()
            if extension not in {".json", ".xml"}: error = "Разрешены только файлы JSON и XML."
            else:
                filename = f"{uuid.uuid4().hex}{extension}"; path = DATA_DIR / filename
                try:
                    with path.open("wb") as destination:
                        for chunk in uploaded.chunks(): destination.write(chunk)
                    data = parse_file(path); checked_files[filename] = {"data": data, "error": ""}; message = "Файл успешно загружен и проверен."
                except (ValueError, TypeError, KeyError, OSError) as exc:
                    path.unlink(missing_ok=True); error = str(exc)
    albums = []
    for path in sorted(DATA_DIR.iterdir()):
        if path.suffix.lower() not in {".json", ".xml"}: continue
        item = {"filename": path.name, "format": path.suffix[1:].upper(), "data": None, "error": ""}
        try: item["data"] = checked_files[path.name]["data"] if path.name in checked_files else parse_file(path)
        except (ValueError, TypeError, KeyError, OSError) as exc: item["error"] = str(exc)
        albums.append(item)
    db_albums = Album.objects.select_related("artist", "genre")
    if request.user.is_authenticated and not request.user.is_staff:
        db_albums = db_albums.filter(owner=request.user)
    return render(request, "myapp/index.html", {"form": form, "albums": albums, "db_albums": db_albums, "message": message, "error": error})


def search_albums(request):
    query = request.GET.get("q", "").strip()
    albums = Album.objects.select_related("artist", "genre").filter(title__icontains=query) | Album.objects.select_related("artist", "genre").filter(artist__name__icontains=query) | Album.objects.select_related("artist", "genre").filter(genre__name__icontains=query)
    if request.user.is_authenticated and not request.user.is_staff: albums = albums.filter(owner=request.user)
    return JsonResponse({"albums": [{"id": a.id, "title": a.title, "artist": a.artist.name, "year": a.year, "genre": a.genre.name, "can_edit": request.user.is_authenticated and (request.user.is_staff or a.owner_id == request.user.id)} for a in albums.distinct()]})


@login_required
def edit_album(request, album_id):
    album = get_object_or_404(Album, id=album_id)
    if not request.user.is_staff and album.owner_id != request.user.id: return HttpResponseForbidden("Нет доступа к этому альбому.")
    form = AlbumModelForm(request.POST or None, instance=album)
    if request.method == "POST" and form.is_valid():
        artist, _ = Artist.objects.get_or_create(name=form.cleaned_data["artist_name"].strip())
        genre, _ = Genre.objects.get_or_create(name=form.cleaned_data["genre_name"].strip())
        duplicate = Album.objects.filter(title=form.cleaned_data["title"], artist=artist, year=form.cleaned_data["year"], genre=genre).exclude(pk=album.pk).exists()
        if duplicate: form.add_error(None, "Такой альбом уже существует.")
        else: form.save(); messages.success(request, "Изменения сохранены."); return redirect("index")
    return render(request, "myapp/edit_album.html", {"form": form, "album": album})


@login_required
@require_POST
def delete_album(request, album_id):
    album = get_object_or_404(Album, id=album_id)
    if not request.user.is_staff and album.owner_id != request.user.id: return JsonResponse({"success": False, "message": "Нет доступа."}, status=403)
    album.delete()
    return JsonResponse({"success": True, "message": "Альбом удалён."})


def register(request):
    form = RegisterForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save(); login(request, user); return redirect("index")
    return render(request, "myapp/register.html", {"form": form})


def _admin_only(user): return user.is_authenticated and user.is_staff


@user_passes_test(_admin_only)
def export_xlsx(request):
    allowed = {"albums": (Album, {"id": "ID", "title": "Название", "artist__name": "Исполнитель", "year": "Год", "genre__name": "Жанр", "owner__username": "Владелец", "created_at": "Создано", "updated_at": "Обновлено"}), "artists": (Artist, {"id": "ID", "name": "Исполнитель", "description": "Описание", "created_at": "Создано", "updated_at": "Обновлено"}), "genres": (Genre, {"id": "ID", "name": "Жанр", "created_at": "Создано", "updated_at": "Обновлено"})}
    selected_table = request.GET.get("table", "albums")
    if selected_table not in allowed: selected_table = "albums"
    model, field_labels = allowed[selected_table]
    selected_fields = request.GET.getlist("fields") or list(field_labels)
    selected_fields = [field for field in selected_fields if field in field_labels]
    if not selected_fields: selected_fields = list(field_labels)
    if request.GET.get("download") == "1":
        workbook = Workbook(); sheet = workbook.active; sheet.title = selected_table
        sheet.append([field_labels[f] for f in selected_fields])
        for row in model.objects.values_list(*selected_fields).iterator(): sheet.append([str(value) if value is not None else "" for value in row])
        response = HttpResponse(content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
        response["Content-Disposition"] = f'attachment; filename="music_library_{selected_table}.xlsx"'
        workbook.save(response); return response
    return render(request, "myapp/export.html", {"tables": allowed, "selected_table": selected_table, "fields": field_labels, "selected_fields": selected_fields})
