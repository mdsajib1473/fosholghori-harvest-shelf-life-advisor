"""Template tags for interface text, icons, form widgets and shared components."""

from functools import lru_cache
from pathlib import Path

from django import template
from django.conf import settings
from django.utils.html import escape
from django.utils.safestring import SafeString, mark_safe

from apps.common.i18n import to_lang_digits, translate

register = template.Library()

ICON_DIR = Path(settings.BASE_DIR) / "templates" / "icons"


@register.simple_tag(takes_context=True)
def t(context: template.Context, key: str, **params: object) -> str:
    """Translate `key` into the language in the context (default Bangla)."""
    return translate(key, context.get("lang", settings.FG_DEFAULT_LANG), **params)


@register.filter
def digits(value: object, lang: str) -> str:
    """Show a value with Bangla digits when lang is bn."""
    return to_lang_digits(value, lang)


@register.filter
def local_name(obj: object, lang: str) -> str:
    """Bangla or English name of a Crop or District (English crop names include the maturity)."""
    if lang == "bn":
        return obj.name_bn
    maturity = getattr(obj, "maturity", "")
    return f"{obj.name_en} ({maturity})" if maturity else obj.name_en


@lru_cache(maxsize=64)
def _icon_markup(name: str) -> str:
    """Read a vendored Lucide SVG once. Names are limited to files in templates/icons."""
    path = (ICON_DIR / f"{name}.svg").resolve()
    if path.parent != ICON_DIR.resolve() or not path.is_file():
        raise template.TemplateSyntaxError(f"Unknown icon: {name}")
    return path.read_text(encoding="utf-8").strip()


@register.simple_tag
def icon(name: str, css: str = "h-5 w-5") -> SafeString:
    """
    Inline a vendored Lucide icon, hidden from screen readers.

    mark_safe is reviewed: the markup comes only from SVG files committed in
    templates/icons, and the class value is escaped.
    """
    svg = _icon_markup(name)
    attrs = f'class="{escape(css)} shrink-0" aria-hidden="true" focusable="false"'
    return mark_safe(svg.replace("<svg ", f"<svg {attrs} ", 1))  # noqa: S308


@register.simple_tag
def widget(field: object) -> str:
    """Render a bound field's widget with aria-invalid and aria-describedby set."""
    describedby = []
    if field.help_text:
        describedby.append(f"{field.auto_id}_help")
    if field.errors:
        describedby.append(f"{field.auto_id}_error")
    attrs = {}
    if field.widget_type not in ("radioselect", "checkbox"):
        attrs["class"] = "field-input appearance-none pr-10" if field.widget_type == "select" else "field-input"
    if describedby:
        attrs["aria-describedby"] = " ".join(describedby)
    if field.errors:
        attrs["aria-invalid"] = "true"
    return field.as_widget(attrs=attrs)


RISK_ICONS = {"safe": "circle-check", "tight": "triangle-alert", "unsafe": "octagon-x"}


@register.inclusion_tag("components/risk_badge.html", takes_context=True)
def risk_badge(context: template.Context, band: str) -> dict:
    """Risk band as text plus icon plus color: safe, tight or unsafe."""
    lang = context.get("lang", settings.FG_DEFAULT_LANG)
    return {"band": band, "icon_name": RISK_ICONS[band], "label": translate(f"risk_{band}", lang), "lang": lang}


@register.inclusion_tag("components/shelf_gauge.html", takes_context=True)
def shelf_gauge(context: template.Context, elapsed_h: float, low_h: float, high_h: float, band: str) -> dict:
    """
    Shelf life gauge geometry, in percent of the track.

    The track runs from harvest (0) to the optimistic end of life. The band
    from now + low to now + high is the window in which spoilage is likely.
    When low and high round to the same hour there is no window (single).
    """
    lang = context.get("lang", settings.FG_DEFAULT_LANG)
    total = max(elapsed_h + high_h, 1)
    now_pct = round(100 * elapsed_h / total, 2)
    low_pct = round(100 * (elapsed_h + low_h) / total, 2)
    elapsed, low, high = round(elapsed_h), round(low_h), round(high_h)
    risk_label = translate(f"risk_{band}", lang)
    single = low == high
    if single:
        sr_text = translate("gauge_sr_single", lang, elapsed=elapsed, n=low, risk=risk_label)
    else:
        sr_text = translate("gauge_sr", lang, elapsed=elapsed, low=low, high=high, risk=risk_label)
    return {
        "lang": lang,
        "band": band,
        "now_pct": now_pct,
        "left_pct": round(low_pct - now_pct, 2),
        "low_pct": low_pct,
        "band_pct": round(100 - low_pct, 2),
        "now_label": translate("gauge_now", lang),
        "start_label": translate("hours_short", lang, n=0),
        "end_label": translate("hours_short", lang, n=round(elapsed_h + high_h)),
        "sr_text": sr_text,
        "single": single,
    }


@register.inclusion_tag("components/data_table.html", takes_context=True)
def data_table(context: template.Context, caption: str, headers: list[dict], rows: list[list]) -> dict:
    """
    Table that stacks into labelled rows on small screens.

    headers: [{"label": str, "numeric": bool}]. rows: lists of cell values.
    """
    lang = context.get("lang", settings.FG_DEFAULT_LANG)
    body = [
        [{"label": h["label"], "numeric": h.get("numeric", False), "value": to_lang_digits(cell, lang) if h.get("numeric") else cell} for h, cell in zip(headers, row)]
        for row in rows
    ]
    return {"caption": caption, "headers": headers, "rows": body}


@register.simple_tag(takes_context=True)
def home_photo(context: template.Context, name: str, css: str = "", eager: bool = False) -> SafeString:
    """
    A home page photo with its real width and height, translated alt text and lazy loading.

    With HOME_MEDIA_CDN set the photo comes from the CDN, and the local
    (WhiteNoise, hashed name) copy is the fallback if the CDN request fails.
    The hero photo is eager and high priority; every other photo is lazy.
    """
    from django.templatetags.static import static

    from apps.common.home_media import PHOTOS

    photo = PHOTOS[name]
    lang = context.get("lang", settings.FG_DEFAULT_LANG)
    local = static(f"img/home/{photo.file}")
    attrs = [f'src="{escape(local)}"']
    if settings.HOME_MEDIA_CDN:
        attrs = [
            f'src="{escape(settings.HOME_MEDIA_CDN)}/{escape(photo.file)}"',
            f'data-fallback="{escape(local)}"',
            'onerror="this.onerror=null;this.src=this.dataset.fallback"',
        ]
    attrs += [
        f'alt="{escape(translate(photo.alt_key, lang))}"',
        f'width="{photo.width}"',
        f'height="{photo.height}"',
        'loading="eager" fetchpriority="high"' if eager else 'loading="lazy"',
        'decoding="async"',
    ]
    if css:
        attrs.append(f'class="{escape(css)}"')
    return mark_safe(f"<img {' '.join(attrs)}>")
