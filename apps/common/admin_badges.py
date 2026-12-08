"""Status badges for the admin: the status text on a tinted background (text plus color, never color alone)."""

from django.utils.html import format_html
from django.utils.safestring import SafeString

# (text color, background) per tone, from the design tokens.
TONES = {
    "ink": ("#1F3D2B", "#F7F4EC"),
    "safe": ("#1B5E36", "#E7F3EB"),
    "amber": ("#7A4A00", "#FBF1DC"),
    "unsafe": ("#8A1A12", "#FCEBE9"),
    "muted": ("#5B6B60", "#FFFFFF"),
}

STATUS_TONES = {
    "draft": "muted",
    "listed": "safe",
    "reserved": "amber",
    "closed": "ink",
    "pending": "amber",
    "accepted": "safe",
    "declined": "muted",
    "answered": "safe",
    "not_found": "ink",
    "retrieval_only": "amber",
    "rate_limited": "unsafe",
}


def status_badge(status: str, label: str) -> SafeString:
    """A rounded badge with the label, tinted by the status. format_html escapes the label."""
    color, background = TONES[STATUS_TONES.get(status, "muted")]
    return format_html(
        '<span style="display:inline-block;padding:2px 8px;border:1px solid {};border-radius:6px;color:{};background:{};font-weight:600">{}</span>',
        color,
        color,
        background,
        label,
    )
