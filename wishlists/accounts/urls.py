# Django Imports
from django.contrib.auth import views as auth_views
from django.urls import include, path

# Local
from . import views
from .forms import LoginForm, StyledPasswordResetForm, StyledSetPasswordForm


# The base template's login dropdown expects a login_form in the context.
LOGIN_FORM_CONTEXT = {"login_form": LoginForm()}


urlpatterns = [
    path("login/", views.account_login, name="account_login"),
    path("logout/", views.account_logout, name="account_logout"),
    path("register/", views.account_registration, name="account_registration"),
    path("activate/<str:uidb64>/<str:token>/", views.activate, name="activate"),
    path(
        "password_reset/",
        auth_views.PasswordResetView.as_view(
            form_class=StyledPasswordResetForm,
            template_name="accounts/password_reset_form.html",
            email_template_name="accounts/password_reset_email.html",
            subject_template_name="accounts/password_reset_subject.txt",
            extra_context=LOGIN_FORM_CONTEXT,
        ),
        name="password_reset",
    ),
    path(
        "password_reset/done/",
        auth_views.PasswordResetDoneView.as_view(
            template_name="accounts/password_reset_done.html",
            extra_context=LOGIN_FORM_CONTEXT,
        ),
        name="password_reset_done",
    ),
    path(
        "reset/<str:uidb64>/<str:token>/",
        auth_views.PasswordResetConfirmView.as_view(
            form_class=StyledSetPasswordForm,
            template_name="accounts/password_reset_confirm.html",
            extra_context=LOGIN_FORM_CONTEXT,
        ),
        name="password_reset_confirm",
    ),
    path(
        "reset/done/",
        auth_views.PasswordResetCompleteView.as_view(
            template_name="accounts/password_reset_complete.html",
            extra_context=LOGIN_FORM_CONTEXT,
        ),
        name="password_reset_complete",
    ),
    path("", include("social_django.urls", namespace="social")),
]
