"""Registration and login forms with labels in the interface language."""

from django import forms
from django.conf import settings
from django.contrib.admin.forms import AdminAuthenticationForm
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.core.exceptions import ValidationError

from apps.common import throttle
from apps.common.i18n import from_lang_digits, translate
from apps.common.sanitize import clean_text
from apps.lots.models import District

from .models import User, bd_phone_validator


class DistrictChoiceField(forms.ModelChoiceField):
    """District select that shows the name in the interface language."""

    def __init__(self, *args, lang: str = "bn", **kwargs):
        """Remember the language used for option labels."""
        self.lang = lang
        super().__init__(*args, **kwargs)

    def label_from_instance(self, obj: District) -> str:
        """Bangla or English district name."""
        return obj.name_bn if self.lang == "bn" else obj.name_en


class RegisterForm(UserCreationForm):
    """Create a farmer or buyer account with district and phone."""

    class Meta:
        model = User
        fields = ("username", "role", "district", "phone")
        widgets = {"role": forms.RadioSelect}

    def __init__(self, *args, lang: str = "bn", **kwargs):
        """Apply labels, help text and choice labels in the given language."""
        super().__init__(*args, **kwargs)
        self.lang = lang
        self.fields["district"] = DistrictChoiceField(
            queryset=District.objects.order_by("name_bn" if lang == "bn" else "name_en"),
            lang=lang,
            empty_label=translate("choose_district", lang),
        )
        self.fields["role"].choices = [
            (User.Role.FARMER, translate("role_farmer", lang)),
            (User.Role.BUYER, translate("role_buyer", lang)),
        ]
        self.fields["phone"].required = True
        self.fields["phone"].widget.attrs.update({"inputmode": "tel", "autocomplete": "tel"})
        labels = {
            "username": ("field_username", "help_username"),
            "role": ("field_role", None),
            "district": ("field_district", None),
            "phone": ("field_phone", "help_phone"),
            "password1": ("field_password", "help_password"),
            "password2": ("field_password2", None),
        }
        for name, (label_key, help_key) in labels.items():
            field = self.fields[name]
            field.label = translate(label_key, lang)
            field.help_text = translate(help_key, lang) if help_key else ""
            field.error_messages["required"] = translate("err_required", lang)

    def clean_username(self) -> str:
        """Strip markup and whitespace before the uniqueness check."""
        return clean_text(self.cleaned_data.get("username"), max_length=150)

    def clean_phone(self) -> str:
        """Accept only an 11 digit Bangladeshi mobile number, typed in Bangla or ASCII digits; store ASCII."""
        phone = from_lang_digits(clean_text(self.cleaned_data.get("phone"), max_length=20)).replace(" ", "").replace("-", "")
        try:
            bd_phone_validator(phone)
        except forms.ValidationError:
            raise forms.ValidationError(translate("err_phone", self.lang)) from None
        return phone


class LoginLimitMixin:
    """
    Refuse a username after LOGIN_FAILURE_LIMIT failed logins within
    LOGIN_FAILURE_WINDOW_MINUTES, before the password is checked, so even the
    right password waits out the window. Counted per username, not per IP:
    behind Render's proxy the client address cannot be trusted.
    """

    limit_lang = "bn"

    def clean(self):
        """Check the failure count, then authenticate; a failed attempt adds to the count."""
        username = self.cleaned_data.get("username") or ""
        if username and throttle.failures("login", username) >= settings.LOGIN_FAILURE_LIMIT:
            raise ValidationError(
                translate("login_limited", self.limit_lang, minutes=settings.LOGIN_FAILURE_WINDOW_MINUTES), code="login_limited"
            )
        try:
            return super().clean()
        except ValidationError:
            if username:
                throttle.add_failure("login", username, settings.LOGIN_FAILURE_WINDOW_MINUTES * 60)
            raise


class AdminLoginForm(LoginLimitMixin, AdminAuthenticationForm):
    """Django admin login with the same failure limit; the admin is in English."""

    limit_lang = "en"


class LoginForm(LoginLimitMixin, AuthenticationForm):
    """Username and password login with labels in the interface language."""

    def __init__(self, request=None, *args, lang: str = "bn", **kwargs):
        """Apply labels and the login error message in the given language."""
        super().__init__(request, *args, **kwargs)
        self.limit_lang = lang
        self.fields["username"].label = translate("field_username", lang)
        self.fields["password"].label = translate("field_password", lang)
        for field in self.fields.values():
            field.error_messages["required"] = translate("err_required", lang)
        self.error_messages = {**self.error_messages, "invalid_login": translate("login_error", lang)}
