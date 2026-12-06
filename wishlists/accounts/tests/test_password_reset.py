from django.contrib.auth.models import User
from django.contrib.auth.tokens import default_token_generator
from django.core import mail
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode


@override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class PasswordResetTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="reset@example.com",
            email="reset@example.com",
            password="Original-password-123",
        )

    def test_password_reset_is_linked_from_login_entry_points(self):
        for path in (reverse("account_login"), reverse("home_page")):
            with self.subTest(path=path):
                self.assertContains(self.client.get(path), reverse("password_reset"))

    def test_reset_pages_render_login_dropdown_fields(self):
        reset_url = reverse(
            "password_reset_confirm",
            kwargs={"uidb64": urlsafe_base64_encode(force_bytes(self.user.pk)), "token": "invalid"},
        )
        for path in (
            reverse("password_reset"),
            reverse("password_reset_done"),
            reset_url,
            reverse("password_reset_complete"),
        ):
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertContains(response, 'placeholder="Enter email address"')
                self.assertContains(response, 'placeholder="Enter password"')

    def test_login_entry_points_hide_social_login(self):
        for path in (reverse("account_login"), reverse("home_page")):
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertNotContains(response, "Or login with one of the providers below")
                self.assertNotContains(response, reverse("social:begin", args=["google"]))

    def test_reset_email_link_uses_https_behind_tls_proxy(self):
        self.client.post(
            reverse("password_reset"),
            {"email": self.user.email},
            HTTP_X_FORWARDED_PROTO="https",
            HTTP_HOST="testserver",
        )
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("https://testserver/accounts/reset/", mail.outbox[0].body)

    def test_reset_form_is_styled_and_sends_email_to_done_page(self):
        response = self.client.get(reverse("password_reset"))
        self.assertTemplateUsed(response, "accounts/password_reset_form.html")
        self.assertContains(response, 'class="form-control"')

        response = self.client.post(reverse("password_reset"), {"email": self.user.email})
        self.assertRedirects(response, reverse("password_reset_done"), fetch_redirect_response=False)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].subject, "Your password reset request from testserver")
        self.assertIn("your reset@example.com testserver account", mail.outbox[0].body)
        self.assertIn("http://testserver/accounts/reset/", mail.outbox[0].body)

        response = self.client.get(reverse("password_reset_done"))
        self.assertTemplateUsed(response, "accounts/password_reset_done.html")
        self.assertContains(response, "If an account exists with that email address")

    def test_valid_reset_link_allows_setting_a_new_password(self):
        reset_url = reverse(
            "password_reset_confirm",
            kwargs={
                "uidb64": urlsafe_base64_encode(force_bytes(self.user.pk)),
                "token": default_token_generator.make_token(self.user),
            },
        )
        response = self.client.get(reset_url, follow=True)
        self.assertTemplateUsed(response, "accounts/password_reset_confirm.html")
        self.assertContains(response, 'name="new_password1"')
        self.assertContains(response, 'class="form-control"')
        self.assertContains(response, 'autocomplete="new-password"', count=2)

        response = self.client.post(
            response.request["PATH_INFO"],
            {
                "new_password1": "A-new-secure-password-2026",
                "new_password2": "A-new-secure-password-2026",
            },
        )
        self.assertRedirects(response, reverse("password_reset_complete"), fetch_redirect_response=False)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("A-new-secure-password-2026"))
        response = self.client.get(reverse("password_reset_complete"))
        self.assertTemplateUsed(response, "accounts/password_reset_complete.html")
        self.assertContains(response, reverse("account_login"))

    def test_invalid_reset_link_offers_a_new_request(self):
        response = self.client.get(
            reverse(
                "password_reset_confirm",
                kwargs={"uidb64": urlsafe_base64_encode(force_bytes(self.user.pk)), "token": "invalid"},
            )
        )
        self.assertTemplateUsed(response, "accounts/password_reset_confirm.html")
        self.assertContains(response, "Request a new reset link")

    def _confirm_url(self, uidb64=None, token=None):
        return reverse(
            "password_reset_confirm",
            kwargs={
                "uidb64": uidb64 or urlsafe_base64_encode(force_bytes(self.user.pk)),
                "token": token or default_token_generator.make_token(self.user),
            },
        )

    def _open_reset_form(self):
        """Follow a valid reset link; returns the URL the new-password form posts to."""
        response = self.client.get(self._confirm_url(), follow=True)
        self.assertTrue(response.context["validlink"])
        return response.request["PATH_INFO"]

    def test_unknown_email_gets_same_response_and_no_email(self):
        response = self.client.post(reverse("password_reset"), {"email": "unknown@example.com"})
        self.assertRedirects(response, reverse("password_reset_done"), fetch_redirect_response=False)
        self.assertEqual(len(mail.outbox), 0)

    def test_inactive_user_gets_no_email(self):
        self.user.is_active = False
        self.user.save()
        response = self.client.post(reverse("password_reset"), {"email": self.user.email})
        self.assertRedirects(response, reverse("password_reset_done"), fetch_redirect_response=False)
        self.assertEqual(len(mail.outbox), 0)

    def test_invalid_email_format_shows_form_error(self):
        response = self.client.post(reverse("password_reset"), {"email": "not-a-valid-email"})
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "accounts/password_reset_form.html")
        self.assertFormError(response.context["form"], "email", "Enter a valid email address.")
        self.assertContains(response, "Enter a valid email address.")
        self.assertEqual(len(mail.outbox), 0)

    def test_corrupted_uid_shows_invalid_link_message(self):
        response = self.client.get(self._confirm_url(uidb64="not-a-real-uid"))
        self.assertFalse(response.context["validlink"])
        self.assertContains(response, "This password reset link is invalid or has expired")
        self.assertNotContains(response, 'name="new_password1"')

    def test_mismatched_passwords_are_rejected(self):
        form_url = self._open_reset_form()
        response = self.client.post(
            form_url,
            {"new_password1": "A-new-secure-password-2026", "new_password2": "A-different-password-2026"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "accounts/password_reset_confirm.html")
        self.assertContains(response, "The two password fields")
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("Original-password-123"))

    def test_reset_link_cannot_be_reused(self):
        reset_url = self._confirm_url()
        form_url = self._open_reset_form()
        self.client.post(
            form_url,
            {"new_password1": "A-new-secure-password-2026", "new_password2": "A-new-secure-password-2026"},
        )

        response = self.client.get(reset_url, follow=True)
        self.assertFalse(response.context["validlink"])
        self.assertContains(response, "This password reset link is invalid or has expired")

    def test_logged_in_user_does_not_see_reset_link(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse("home_page"))
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, reverse("password_reset"))
