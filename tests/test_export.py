from io import BytesIO
from openpyxl import load_workbook
from django.test import TestCase
from django.urls import reverse
from .helpers import create_user, create_album


class ExportTests(TestCase):
    def setUp(self):
        self.user = create_user()
        self.admin = create_user("export_admin", is_staff=True, is_superuser=True)
        create_album(self.user, "Exported album", "Export artist", "Export genre", 2020)

    def test_guest_and_regular_user_cannot_export(self):
        url = reverse("export_xlsx")
        self.assertEqual(self.client.get(url).status_code, 302)
        self.client.force_login(self.user)
        self.assertEqual(self.client.get(url).status_code, 302)

    def test_admin_can_open_export_page(self):
        self.client.force_login(self.admin)
        response = self.client.get(reverse("export_xlsx"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "myapp/export.html")

    def test_xlsx_contains_only_selected_table_and_columns(self):
        self.client.force_login(self.admin)
        response = self.client.get(reverse("export_xlsx"), {
            "table": "albums", "fields": ["title", "year"], "download": "1",
        })
        self.assertEqual(response.status_code, 200)
        self.assertIn("spreadsheetml", response["Content-Type"])
        workbook = load_workbook(BytesIO(response.content), read_only=True)
        sheet = workbook["albums"]
        rows = list(sheet.values)
        self.assertEqual(rows[0], ("Название", "Год"))
        self.assertEqual(rows[1], ("Exported album", 2020))
        self.assertEqual(sheet.max_column, 2)
        workbook.close()

    def test_invalid_table_and_fields_are_filtered_safely(self):
        self.client.force_login(self.admin)
        response = self.client.get(reverse("export_xlsx"), {
            "table": "not_a_table", "fields": ["not_a_field"], "download": "1",
        })
        self.assertEqual(response.status_code, 200)
        workbook = load_workbook(BytesIO(response.content), read_only=True)
        self.assertEqual(workbook.active.title, "albums")
        self.assertEqual(workbook.active.max_column, 8)
        workbook.close()
