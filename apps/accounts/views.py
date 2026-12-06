"""Registration, login and logout views."""

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.views import LoginView, LogoutView
from django.http import HttpRequest, HttpResponse
from django.shortcuts import redirect, render
from django.utils import translation

from apps.common.i18n import get_lang, translate

from .forms import LoginForm, RegisterForm


def register(request: HttpRequest) -> HttpResponse:
    """Create an account and log the new user in."""
    if request.user.is_authenticated:
        return redirect("home")
    lang = get_lang(request)
    # Django's built in password messages follow the interface language.
    with translation.override(lang):
        form = RegisterForm(request.POST or None, lang=lang)
        if request.method == "POST" and form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, translate("msg_registered", lang))
            return redirect("home")
        return render(request, "accounts/register.html", {"form": form})


class FGLoginView(LoginView):
    """Login page with a form labelled in the interface language."""

    template_name = "accounts/login.html"
    authentication_form = LoginForm
    redirect_authenticated_user = True

    def get_form_kwargs(self) -> dict:
        """Pass the interface language to the form."""
        return {**super().get_form_kwargs(), "lang": get_lang(self.request)}


class FGLogoutView(LogoutView):
    """POST only logout that confirms with a message."""

    def post(self, request: HttpRequest, *args, **kwargs) -> HttpResponse:
        """Log out, then add the confirmation message to the new session."""
        lang = get_lang(request)
        response = super().post(request, *args, **kwargs)
        messages.info(request, translate("msg_logged_out", lang))
        return response
