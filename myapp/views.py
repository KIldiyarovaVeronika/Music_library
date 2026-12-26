import json
import uuid
import xml.etree.ElementTree as ET
from pathlib import Path
from openpyxl import Workbook
from datetime import datetime, time
from django.utils import timezone

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required, user_passes_test
from django.http import JsonResponse, HttpResponse, HttpResponseForbidden
from django.shortcuts import render, get_object_or_404, redirect
from django.views.decorators.http import require_POST

from .forms import AlbumForm, AlbumModelForm, RegisterForm, validate_album, REQUIRED_FIELDS
from .models import Album, Artist, Genre


# Папка для хранения загруженных и созданных JSON/XML-файлов.
DATA_DIR = Path(settings.MEDIA_ROOT) / "album_files"
DATA_DIR.mkdir(parents=True, exist_ok=True)


def parse_file(path):
    """Читает JSON/XML-файл и проверяет корректность данных альбома."""

    # Если файл имеет формат JSON, загружаем его содержимое.
    if path.suffix.lower() == ".json":
        try:
            with path.open("r", encoding="utf-8") as file:
                data = json.load(file)
        except (json.JSONDecodeError, UnicodeError) as exc:
            raise ValueError("Файл содержит ошибку JSON или имеет неверную кодировку UTF-8.") from exc

    # Если файл имеет формат XML, разбираем его структуру.
    elif path.suffix.lower() == ".xml":
        try:
            root = ET.parse(path).getroot()
        except ET.ParseError as exc:
            raise ValueError("Файл содержит ошибку XML.") from exc

        # Проверяем, что корневой элемент называется album.
        if root.tag != "album":
            raise ValueError("Корневой элемент XML должен называться album.")

        data = {}

        # Получаем из XML обязательные поля альбома.
        for field in REQUIRED_FIELDS:
            element = root.find(field)

            # Проверяем наличие каждого обязательного поля и его значения.
            if element is None or element.text is None:
                raise ValueError(f"Отсутствует поле «{field}» в XML-файле.")

            data[field] = element.text

        # Преобразуем год выпуска из строки в целое число.
        try:
            data["year"] = int(data["year"])
        except ValueError as exc:
            raise ValueError("Год выпуска должен быть целым числом.") from exc

    else:
        raise ValueError("Поддерживаются только JSON и XML.")

    # Проверяем полученные данные с помощью общей функции валидации.
    errors = validate_album(data)

    # Если найдены ошибки, прекращаем обработку файла.
    if errors:
        raise ValueError(" ".join(errors.values()))

    return data


def save_album_file(data, file_format):
    """Сохраняет данные альбома в JSON- или XML-файл."""

    # Создаём уникальное имя файла, чтобы избежать совпадения имён.
    filename = f"{uuid.uuid4().hex}.{file_format}"
    path = DATA_DIR / filename

    # Сохраняем данные в формате JSON.
    if file_format == "json":
        with path.open("w", encoding="utf-8") as file:
            json.dump(data, file, ensure_ascii=False, indent=4)

    # Для XML создаём корневой элемент и добавляем поля альбома.
    else:
        root = ET.Element("album")

        for key in REQUIRED_FIELDS:
            ET.SubElement(root, key).text = str(data[key])

        # Формируем XML-документ с отступами и объявлением кодировки.
        tree = ET.ElementTree(root)
        ET.indent(tree, space="    ")
        tree.write(path, encoding="utf-8", xml_declaration=True)

    return filename


def index(request):
    """Главная страница: добавление альбомов, загрузка файлов и вывод каталога."""

    # Создаём пустую форму и переменные для сообщений пользователю.
    form = AlbumForm()
    message = error = ""
    checked_files = {}

    # Обрабатываем отправку формы добавления альбома.
    if request.method == "POST" and "save_album" in request.POST:

        # Добавлять альбомы могут только авторизованные пользователи.
        if not request.user.is_authenticated:
            return redirect("login")

        form = AlbumForm(request.POST)

        # Проверяем корректность введённых данных.
        if form.is_valid():
            data = {
                "title": form.cleaned_data["title"].strip(),
                "artist": form.cleaned_data["artist_name"],
                "year": form.cleaned_data["year"],
                "genre": form.cleaned_data["genre_name"]
            }

            # Определяем, куда пользователь хочет сохранить альбом.
            if form.cleaned_data["storage_type"] == "database":

                # Получаем исполнителя и жанр или создаём их, если их ещё нет.
                artist, _ = Artist.objects.get_or_create(name=data["artist"])
                genre, _ = Genre.objects.get_or_create(name=data["genre"])

                # Проверяем, нет ли такого альбома в базе данных.
                duplicate = Album.objects.filter(
                    title=data["title"],
                    artist=artist,
                    year=data["year"],
                    genre=genre
                ).exists()

                if duplicate:
                    error = "Такой альбом уже существует в базе данных."
                else:
                    # Создаём запись и связываем её с текущим пользователем.
                    Album.objects.create(
                        title=data["title"],
                        artist=artist,
                        year=data["year"],
                        genre=genre,
                        owner=request.user
                    )
                    message = "Альбом успешно добавлен в базу данных."

            else:
                # Если выбрано сохранение в файл, создаём JSON или XML.
                save_album_file(data, form.cleaned_data["file_format"])
                message = "Альбом успешно сохранён в файл."

            # Очищаем форму после успешного добавления.
            if not error:
                form = AlbumForm()

    # Обрабатываем загрузку JSON/XML-файла с компьютера пользователя.
    elif request.method == "POST" and "upload_file" in request.POST:

        # Загрузка файлов доступна только авторизованным пользователям.
        if not request.user.is_authenticated:
            return redirect("login")

        uploaded = request.FILES.get("data_file")

        # Проверяем, выбран ли файл.
        if not uploaded:
            error = "Выберите файл для загрузки."

        # Ограничиваем размер загружаемого файла двумя мегабайтами.
        elif uploaded.size > 2 * 1024 * 1024:
            error = "Размер файла не должен превышать 2 МБ."

        else:
            # Проверяем расширение загружаемого файла.
            extension = Path(uploaded.name).suffix.lower()

            if extension not in {".json", ".xml"}:
                error = "Разрешены только файлы JSON и XML."

            else:
                # Генерируем собственное имя файла, не используя имя пользователя.
                filename = f"{uuid.uuid4().hex}{extension}"
                path = DATA_DIR / filename

                try:
                    # Записываем загруженный файл в папку проекта частями.
                    with path.open("wb") as destination:
                        for chunk in uploaded.chunks():
                            destination.write(chunk)

                    # Проверяем структуру и содержимое загруженного файла.
                    data = parse_file(path)

                    checked_files[filename] = {"data": data, "error": ""}
                    message = "Файл успешно загружен и проверен."

                except (ValueError, TypeError, KeyError, OSError) as exc:
                    # При ошибке удаляем некорректный файл.
                    path.unlink(missing_ok=True)
                    error = str(exc)

    # Получаем список JSON/XML-файлов, находящихся в папке хранения.
    albums = []

    for path in sorted(DATA_DIR.iterdir()):

        # Пропускаем файлы неподдерживаемых форматов.
        if path.suffix.lower() not in {".json", ".xml"}:
            continue

        # Подготавливаем данные для отображения файла на странице.
        item = {
            "filename": path.name,
            "format": path.suffix[1:].upper(),
            "data": None,
            "error": ""
        }

        try:
            # Используем уже проверенные данные или повторно читаем файл.
            item["data"] = (
                checked_files[path.name]["data"]
                if path.name in checked_files
                else parse_file(path)
            )

        except (ValueError, TypeError, KeyError, OSError) as exc:
            # Сохраняем сообщение об ошибке, чтобы показать его пользователю.
            item["error"] = str(exc)

        albums.append(item)

    # Получаем альбомы из базы данных вместе с данными исполнителей и жанров.
    db_albums = Album.objects.select_related("artist", "genre")

    # Обычный пользователь видит только собственные альбомы.
    # Администратор может просматривать все записи.
    if request.user.is_authenticated and not request.user.is_staff:
        db_albums = db_albums.filter(owner=request.user)

    # Передаём данные и сообщения в HTML-шаблон главной страницы.
    return render(request, "myapp/index.html", {
        "form": form,
        "albums": albums,
        "db_albums": db_albums,
        "message": message,
        "error": error
    })


def search_albums(request):
    """Выполняет поиск альбомов по названию, исполнителю или жанру."""

    # Получаем поисковый запрос из адресной строки и убираем лишние пробелы.
    query = request.GET.get("q", "").strip()

    # Ищем совпадения сразу по трём полям.
    # icontains выполняет поиск без учёта регистра.
    albums = (
        Album.objects.select_related("artist", "genre").filter(title__icontains=query)
        | Album.objects.select_related("artist", "genre").filter(artist__name__icontains=query)
        | Album.objects.select_related("artist", "genre").filter(genre__name__icontains=query)
    )

    # Ограничиваем результаты собственными альбомами обычного пользователя.
    if request.user.is_authenticated and not request.user.is_staff:
        albums = albums.filter(owner=request.user)

    # Преобразуем найденные записи в JSON для передачи браузеру.
    return JsonResponse({
        "albums": [
            {
                "id": a.id,
                "title": a.title,
                "artist": a.artist.name,
                "year": a.year,
                "genre": a.genre.name,
                "can_edit": request.user.is_authenticated and (
                    request.user.is_staff or a.owner_id == request.user.id
                )
            }
            for a in albums.distinct()
        ]
    })


@login_required
def edit_album(request, album_id):
    """Изменяет данные выбранного альбома."""

    # Получаем альбом по его ID или возвращаем ошибку 404.
    album = get_object_or_404(Album, id=album_id)

    # Проверяем, принадлежит ли альбом пользователю.
    # Администратор может редактировать любые записи.
    if not request.user.is_staff and album.owner_id != request.user.id:
        return HttpResponseForbidden("Нет доступа к этому альбому.")

    # Создаём форму с текущими данными альбома.
    form = AlbumModelForm(request.POST or None, instance=album)

    # Если форма отправлена и данные прошли проверку, сохраняем изменения.
    if request.method == "POST" and form.is_valid():

        # Получаем или создаём исполнителя и жанр.
        artist, _ = Artist.objects.get_or_create(
            name=form.cleaned_data["artist_name"].strip()
        )
        genre, _ = Genre.objects.get_or_create(
            name=form.cleaned_data["genre_name"].strip()
        )

        # Проверяем, не существует ли другой альбом с такими же данными.
        duplicate = Album.objects.filter(
            title=form.cleaned_data["title"],
            artist=artist,
            year=form.cleaned_data["year"],
            genre=genre
        ).exclude(pk=album.pk).exists()

        if duplicate:
            form.add_error(None, "Такой альбом уже существует.")
        else:
            # Сохраняем изменения и показываем сообщение об успехе.
            form.save()
            messages.success(request, "Изменения сохранены.")
            return redirect("index")

    # Отображаем форму редактирования.
    return render(request, "myapp/edit_album.html", {
        "form": form,
        "album": album
    })


@login_required
@require_POST
def delete_album(request, album_id):
    """Удаляет выбранный альбом."""

    # Находим альбом по ID.
    album = get_object_or_404(Album, id=album_id)

    # Проверяем права пользователя на удаление записи.
    if not request.user.is_staff and album.owner_id != request.user.id:
        return JsonResponse(
            {"success": False, "message": "Нет доступа."},
            status=403
        )

    # Удаляем альбом из базы данных.
    album.delete()

    # Возвращаем результат операции в формате JSON.
    return JsonResponse({"success": True, "message": "Альбом удалён."})


def register(request):
    """Регистрирует нового пользователя и выполняет вход."""

    # Создаём форму регистрации, передавая в неё данные при отправке.
    form = RegisterForm(request.POST or None)

    # Если форма отправлена и все проверки пройдены, создаём пользователя.
    if request.method == "POST" and form.is_valid():
        user = form.save()

        # Автоматически авторизуем пользователя после регистрации.
        login(request, user)

        return redirect("index")

    # Показываем страницу регистрации.
    return render(request, "myapp/register.html", {"form": form})


def _admin_only(user):
    """Проверяет, авторизован ли пользователь и имеет ли он права администратора."""

    return user.is_authenticated and user.is_staff


@user_passes_test(_admin_only)
def export_xlsx(request):
    """Формирует Excel-файл с выбранными данными из базы данных."""

    # Определяем доступные таблицы, модели и названия столбцов для Excel.
    allowed = {
        "albums": (
            Album,
            {
                "id": "ID",
                "title": "Название",
                "artist__name": "Исполнитель",
                "year": "Год",
                "genre__name": "Жанр",
                "owner__username": "Владелец",
                "created_at": "Создано",
                "updated_at": "Обновлено"
            }
        ),
        "artists": (
            Artist,
            {
                "id": "ID",
                "name": "Исполнитель",
                "description": "Описание",
                "created_at": "Создано",
                "updated_at": "Обновлено"
            }
        ),
        "genres": (
            Genre,
            {
                "id": "ID",
                "name": "Жанр",
                "created_at": "Создано",
                "updated_at": "Обновлено"
            }
        )
    }

    # Получаем выбранную таблицу из параметров адресной строки.
    selected_table = request.GET.get("table", "albums")

    # Если передано неизвестное название таблицы, выбираем альбомы.
    if selected_table not in allowed:
        selected_table = "albums"

    model, field_labels = allowed[selected_table]

    # Получаем список выбранных столбцов или используем все доступные.
    selected_fields = request.GET.getlist("fields") or list(field_labels)

    # Оставляем только те поля, которые разрешены для экспорта.
    selected_fields = [
        field for field in selected_fields
        if field in field_labels
    ]

    # Если не осталось ни одного допустимого поля, выбираем все.
    if not selected_fields:
        selected_fields = list(field_labels)

    # Проверяем, запросил ли администратор скачивание файла.
    if request.GET.get("download") == "1":

        # Создаём новую книгу Excel и выбираем активный лист.
        workbook = Workbook()
        sheet = workbook.active
        sheet.title = selected_table

        # Добавляем названия столбцов в первую строку таблицы.
        sheet.append([field_labels[f] for f in selected_fields])

        # Получаем данные из выбранной модели и записываем их в Excel.
        # Получаем данные из выбранной модели и записываем их в Excel.
        for row in model.objects.values_list(*selected_fields).iterator():
            excel_row = []

        for value in row:
        # Excel не поддерживает даты и время с часовым поясом.
            if isinstance(value, datetime) and timezone.is_aware(value):
                value = timezone.make_naive(value)

            elif isinstance(value, time) and value.tzinfo is not None:
                value = value.replace(tzinfo=None)

            excel_row.append(value if value is not None else "")

        sheet.append(excel_row)

        # Создаём HTTP-ответ с типом Excel-файла.
        response = HttpResponse(
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )

        # Указываем браузеру, что ответ нужно скачать как файл.
        response["Content-Disposition"] = (
            f'attachment; filename="music_library_{selected_table}.xlsx"'
        )

        # Записываем сформированную книгу в ответ и возвращаем его браузеру.
        workbook.save(response)
        return response

    # Если скачивание ещё не запрошено, показываем страницу настройки экспорта.
    return render(request, "myapp/export.html", {
        "tables": allowed,
        "selected_table": selected_table,
        "fields": field_labels,
        "selected_fields": selected_fields
    })
