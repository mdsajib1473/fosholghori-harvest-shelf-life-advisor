"""Registration, login and logout views."""

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.views import LoginView, LogoutView
from django.http import Http404, HttpRequest, HttpResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import translation
from django.views.decorators.http import require_POST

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
            return redirect(home_for(user))
        return render(request, "accounts/register.html", {"form": form})


def home_for(user) -> str:
    """Where a user lands after logging in: farmers on their lots, buyers on the board."""
    if getattr(user, "role", None) == "buyer":
        return reverse("market_board")
    if getattr(user, "role", None) == "farmer":
        return reverse("lot_dashboard")
    return reverse("home")


class FGLoginView(LoginView):
    """Login page with a form labelled in the interface language, and demo buttons in demo mode."""

    template_name = "accounts/login.html"
    authentication_form = LoginForm
    redirect_authenticated_user = True

    def get_form_kwargs(self) -> dict:
        """Pass the interface language to the form."""
        return {**super().get_form_kwargs(), "lang": get_lang(self.request)}

    def get_context_data(self, **kwargs) -> dict:
        """Show the one-click demo buttons only when DEMO_MODE is on."""
        return {**super().get_context_data(**kwargs), "demo_mode": settings.DEMO_MODE}

    def get_default_redirect_url(self) -> str:
        """Without a safe ?next=, land on the page for the user's role."""
        return home_for(self.request.user)


@require_POST
def demo_login(request: HttpRequest, role: str) -> HttpResponse:
    """
    One click login as the demo farmer or demo buyer. Only routed when
    DEMO_MODE is on (see urls.py). Refreshes stale sample lots first.
    """
    from .demo import ensure_demo_data

    if role not in ("farmer", "buyer"):
        raise Http404
    farmer, buyer, _ = ensure_demo_data()
    user = {"farmer": farmer, "buyer": buyer}[role]
    login(request, user, backend="django.contrib.auth.backends.ModelBackend")
    return redirect(home_for(user))


class FGLogoutView(LogoutView):
    """POST only logout that confirms with a message."""

    def post(self, request: HttpRequest, *args, **kwargs) -> HttpResponse:
        """Log out, then add the confirmation message to the new session."""
        lang = get_lang(request)
        response = super().post(request, *args, **kwargs)
        messages.info(request, translate("msg_logged_out", lang))
        return response
