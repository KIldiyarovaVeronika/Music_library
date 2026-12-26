from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from .helpers import create_user, create_album


class SecurityTests(TestCase):
    def test_password_is_not_stored_as_plain_text(self):
        user = create_user(password="StrongPass!234")
        user.refresh_from_db()
        self.assertNotEqual(user.password, "StrongPass!234")
        self.assertTrue(user.check_password("StrongPass!234"))
        self.assertTrue(user.password.startswith("pbkdf2_sha256$") or "$" in user.password)

    def test_xss_payload_is_escaped_in_html(self):
        user = create_user()
        self.client.force_login(user)
        create_album(user, title="<script>alert(1)</script>", artist_name="XSS artist")
        response = self.client.get(reverse("index"))
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "<script>alert(1)</script>")
        self.assertContains(response, "&lt;script&gt;", html=False)

    def test_other_user_cannot_delete_album(self):
        owner = create_user("owner")
        intruder = create_user("intruder")
        album = create_album(owner)
        self.client.force_login(intruder)
        response = self.client.post(reverse("delete_album", args=[album.pk]))
        self.assertEqual(response.status_code, 403)
        self.assertTrue(album.__class__.objects.filter(pk=album.pk).exists())
