# Django Imports
from django.contrib.auth import SESSION_KEY
from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

# Local
from ..forms import LoginForm


class LoginViewTest(TestCase):
    def test_displays_login_form(self):
        response = self.client.get("/accounts/login/")
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "login.html")
        self.assertIsInstance(response.context["login_form"], LoginForm)


class LoginFailureGuidanceTest(TestCase):
    password = "TestPassword123!"
    guidance = "If you recently registered, check your email (including spam) for the account activation link."

    @classmethod
    def setUpTestData(cls):
        cls.active_user = User.objects.create_user(
            username="active@example.com", email="active@example.com", password=cls.password
        )
        cls.inactive_user = User.objects.create_user(
            username="inactive@example.com", email="inactive@example.com", password=cls.password, is_active=False
        )

    def test_failed_login_shows_same_activation_guidance_without_disclosing_account_status(self):
        failures = (
            (self.inactive_user.email, self.password),
            (self.active_user.email, "wrong-password"),
            ("unknown@example.com", self.password),
        )
        feedback = []
        for email, password in failures:
            with self.subTest(email=email):
                response = self.client.post(reverse("account_login"), {"email": email, "password": password})
                feedback.append(list(response.context["login_form"].non_field_errors()))
                self.assertContains(response, self.guidance)
                self.assertContains(response, 'role="alert"')
                self.assertNotIn(SESSION_KEY, self.client.session)
        self.assertEqual(feedback, [feedback[0]] * len(failures))
        self.inactive_user.refresh_from_db()
        self.assertFalse(self.inactive_user.is_active)

    def test_initial_login_page_does_not_display_failure_alert(self):
        response = self.client.get(reverse("account_login"))
        self.assertNotContains(response, self.guidance)

    def test_activated_user_can_still_sign_in(self):
        response = self.client.post(
            reverse("account_login"), {"email": self.active_user.email, "password": self.password}
        )
        self.assertRedirects(response, "/", fetch_redirect_response=False)
        self.assertEqual(self.client.session[SESSION_KEY], str(self.active_user.pk))
