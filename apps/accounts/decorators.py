"""Role checks for views: log in first, then only the given role may continue (others get 403)."""

from collections.abc import Callable
from functools import wraps

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.http import HttpRequest, HttpResponse

from apps.common.i18n import get_lang, translate


def role_required(role: str, message_key: str) -> Callable:
    """Decorator factory: login required, then request.user.role must equal `role`."""

    def decorator(view: Callable) -> Callable:
        """Wrap one view."""

        @login_required
        @wraps(view)
        def wrapped(request: HttpRequest, *args, **kwargs) -> HttpResponse:
            """Refuse users with another role."""
            if request.user.role != role:
                raise PermissionDenied(translate(message_key, get_lang(request)))
            return view(request, *args, **kwargs)

        return wrapped

    return decorator


farmer_required = role_required("farmer", "msg_farmers_only")
buyer_required = role_required("buyer", "msg_buyers_only")
