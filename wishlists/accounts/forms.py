# Django Imports
from django import forms
from django.contrib.auth.forms import PasswordResetForm, SetPasswordForm, UserCreationForm  # , AuthenticationForm
from django.contrib.auth.models import User


class LoginForm(forms.ModelForm):
    remember_me = forms.BooleanField(
        required=False,
        initial=True,
        widget=forms.CheckboxInput(attrs={"class": "form-check-input"}),
    )

    class Meta:
        model = User
        fields = ("email", "password")
        widgets = {
            "email": forms.EmailInput(attrs={"placeholder": "Enter email address", "class": "form-control"}),
            "password": forms.PasswordInput(attrs={"placeholder": "Enter password", "class": "form-control"}),
        }


class RegistrationForm(UserCreationForm):
    class Meta:
        model = User
        fields = (
            "first_name",
            "last_name",
            "username",
            "email",
            "password1",
            "password2",
        )
        widgets = {
            "first_name": forms.TextInput(attrs={"placeholder": "Enter your first name", "class": "form-control"}),
            "last_name": forms.TextInput(attrs={"placeholder": "Enter your last name", "class": "form-control"}),
            "username": forms.EmailInput(attrs={"placeholder": "Enter email address", "class": "form-control"}),
            "password1": forms.PasswordInput(attrs={"placeholder": "Enter your password", "class": "form-control"}),
            "password2": forms.PasswordInput(
                attrs={
                    "placeholder": "Enter the same password again",
                    "class": "form-control",
                }
            ),
        }

    def clean_email(self):
        data = self.cleaned_data["username"]
        return data


class StyledPasswordResetForm(PasswordResetForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["email"].widget.attrs.update(
            {
                "class": "form-control",
                "autocomplete": "email",
                "placeholder": "Enter your account email",
            }
        )


class StyledSetPasswordForm(SetPasswordForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["new_password1"].widget.attrs.update(
            {"class": "form-control", "autocomplete": "new-password", "placeholder": "Enter a new password"}
        )
        self.fields["new_password2"].widget.attrs.update(
            {"class": "form-control", "autocomplete": "new-password", "placeholder": "Enter the same password again"}
        )
