import json
import tempfile
from pathlib import Path
from django.test import SimpleTestCase, TestCase, override_settings
from myapp import views


class FileImportTests(SimpleTestCase):
    def test_parse_valid_json(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "album.json"
            path.write_text(json.dumps({"title": "Album", "artist": "Artist",
                "year": 2020, "genre": "Rock"}), encoding="utf-8")
            self.assertEqual(views.parse_file(path)["title"], "Album")

    def test_parse_rejects_invalid_json_and_unsupported_extension(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "bad.json"
            path.write_text("{broken", encoding="utf-8")
            with self.assertRaises(ValueError):
                views.parse_file(path)
            unsupported = Path(directory) / "file.txt"
            unsupported.write_text("text", encoding="utf-8")
            with self.assertRaises(ValueError):
                views.parse_file(unsupported)

    def test_save_and_parse_xml_round_trip(self):
        with tempfile.TemporaryDirectory() as directory:
            with override_settings(MEDIA_ROOT=directory):
                original_dir = views.DATA_DIR
                views.DATA_DIR = Path(directory)
                try:
                    data = {"title": "XML album", "artist": "XML artist",
                            "year": 2020, "genre": "Electronic"}
                    filename = views.save_album_file(data, "xml")
                    self.assertEqual(views.parse_file(Path(directory) / filename), data)
                finally:
                    views.DATA_DIR = original_dir


class UploadViewTests(TestCase):
    def test_guest_cannot_upload_file(self):
        from django.core.files.uploadedfile import SimpleUploadedFile
        response = self.client.post("/", {
            "upload_file": "1",
            "data_file": SimpleUploadedFile("album.json", b"{}", content_type="application/json"),
        })
        self.assertEqual(response.status_code, 302)

    def test_authenticated_user_can_upload_valid_json(self):
        import tempfile
        from pathlib import Path
        from unittest.mock import patch
        from django.core.files.uploadedfile import SimpleUploadedFile
        from .helpers import create_user

        user = create_user()
        payload = json.dumps({"title": "Uploaded album", "artist": "Uploaded artist",
                              "year": 2020, "genre": "Ambient"}).encode("utf-8")
        with tempfile.TemporaryDirectory() as directory:
            with patch("myapp.views.DATA_DIR", Path(directory)):
                self.client.force_login(user)
                response = self.client.post("/", {
                    "upload_file": "1",
                    "data_file": SimpleUploadedFile("client_name.json", payload,
                                                     content_type="application/json"),
                })
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, "Файл успешно загружен и проверен.")
                saved_files = list(Path(directory).glob("*.json"))
                self.assertEqual(len(saved_files), 1)
                self.assertNotEqual(saved_files[0].name, "client_name.json")

    def test_invalid_uploaded_file_is_deleted(self):
        import tempfile
        from pathlib import Path
        from unittest.mock import patch
        from django.core.files.uploadedfile import SimpleUploadedFile
        from .helpers import create_user

        user = create_user()
        with tempfile.TemporaryDirectory() as directory:
            with patch("myapp.views.DATA_DIR", Path(directory)):
                self.client.force_login(user)
                response = self.client.post("/", {
                    "upload_file": "1",
                    "data_file": SimpleUploadedFile("broken.json", b"{bad json",
                                                     content_type="application/json"),
                })
                self.assertEqual(response.status_code, 200)
                self.assertEqual(list(Path(directory).iterdir()), [])
