"""
Language checks over the whole interface.

Every i18n key used in templates or code exists; rendered Bangla pages use
Bangla digits in visible text, and never in links, form targets or English
spans such as model names.
"""

import re
from html.parser import HTMLParser
from pathlib import Path
from unittest import mock

from django.conf import settings
from django.core.cache import cache
from django.core.management import call_command
from django.test import TestCase

from apps.accounts.demo import ensure_demo_data
from apps.common.home_media import PHOTOS
from apps.common.i18n import STRINGS
from apps.engine.shelf_life import SAFE, TIGHT, UNSAFE
from apps.knowledge import retrieval
from apps.lots.models import District, Lot
from apps.lots.views import QUICK_INITIAL
from apps.market.test_story import TOMATO_PASSAGE, FakeProvider
from apps.market.tests import weather

ROOT = Path(settings.BASE_DIR)
TEMPLATE_KEY = re.compile(r"""{%\s*t\s+["']([a-z0-9_]+)["']""")
TEMPLATE_PREFIX = re.compile(r"""{%\s*t\s+["']([a-z0-9_]+_)["']\|add:""")
CODE_KEY = re.compile(r"""translate\(\s*["']([a-z0-9_]+)["']""")
# Keys passed through a variable: (label_key, help_key) tuples and similar.
TUPLE_KEY = re.compile(r"""\(\s*["']((?:field|help|msg|err|label)_[a-z0-9_]+)["']""")
ASCII_DIGIT = re.compile(r"[0-9]")
BANGLA_DIGIT = re.compile(r"[০-৯]")
# Attributes that hold URLs or code, never shown as text.
CODE_ATTRS = {"href", "src", "action", "hx-get", "hx-post", "hx-target", "hx-headers", "id", "for", "name", "aria-controls",
              "aria-describedby", "aria-labelledby", "viewbox", "d", "points", "x", "y", "width", "height", "value", "type"}
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr", "path", "circle",
        "line", "polyline", "polygon", "rect"}
# Visible text that is allowed to keep ASCII digits on a Bangla page.
ALLOWED_ASCII = ("CC BY 4.0", "Open-Meteo.com", "Qwen3.5", "WCAG")


class PageText(HTMLParser):
    """Collects visible text (outside script, style and lang="en") and code attributes."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack: list[tuple[str, bool]] = []
        self.text: list[str] = []
        self.english: list[str] = []
        self.code: list[str] = []

    def handle_starttag(self, tag, attrs):
        """Track English and hidden regions; collect code attributes."""
        attrs = dict(attrs)
        # A number the user types or reads in a text box follows the interface digits.
        typed = tag == "input" and attrs.get("type", "text") == "text"
        for name, value in attrs.items():
            if typed and name == "value":
                continue
            if value and (name in CODE_ATTRS or name.startswith("hx-") or name.startswith("data-")):
                self.code.append(f"{tag}[{name}]={value}")
        english = attrs.get("lang") == "en" or tag in {"script", "style", "svg"}
        if tag not in VOID:
            self.stack.append((tag, english))

    def handle_startendtag(self, tag, attrs):
        """Self closing tags only carry attributes."""
        self.handle_starttag(tag, attrs)
        if tag not in VOID and self.stack and self.stack[-1][0] == tag:
            self.stack.pop()

    def handle_endtag(self, tag):
        """Pop up to the matching open tag."""
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i][0] == tag:
                del self.stack[i:]
                break

    def handle_data(self, data):
        """Sort text into English regions and the rest."""
        if any(english for _, english in self.stack):
            self.english.append(data)
        else:
            self.text.append(data)


def scan(html: str) -> PageText:
    """Parse one rendered page."""
    parser = PageText()
    parser.feed(html)
    return parser


class KeyCoverageTests(TestCase):
    def test_every_key_used_exists(self):
        used = set()
        for path in (ROOT / "templates").rglob("*.html"):
            text = path.read_text(encoding="utf-8")
            used |= {(k, path.name) for k in TEMPLATE_KEY.findall(text) if not k.endswith("_")}
        for path in (ROOT / "apps").rglob("*.py"):
            if path.name.startswith("test") or "migrations" in path.parts:
                continue
            text = path.read_text(encoding="utf-8")
            used |= {(k, path.name) for k in CODE_KEY.findall(text) + TUPLE_KEY.findall(text)}
        missing = sorted(f"{key} ({where})" for key, where in used if key not in STRINGS)
        self.assertEqual(missing, [])
        self.assertGreater(len(used), 100)

    def test_dynamic_keys_exist(self):
        expected = [f"risk_{band}" for band in (SAFE, TIGHT, UNSAFE)]
        expected += [f"storage_{key}" for key in settings.STORAGE_CONDITION_OFFSETS]
        expected += [f"option_{kind}" for kind in ("now", "market", "hold")]
        expected += [f"provider_{name}" for name in settings.PROVIDER_ORDER]
        expected += [f"faq_{part}{n}" for part in ("q", "a") for n in range(1, 6)]
        expected += [photo.alt_key for photo in PHOTOS.values()]
        for path in (ROOT / "templates").rglob("*.html"):
            for prefix in TEMPLATE_PREFIX.findall(path.read_text(encoding="utf-8")):
                self.assertTrue(any(k.startswith(prefix) for k in STRINGS), prefix)
        self.assertEqual([k for k in expected if k not in STRINGS], [])


class BanglaPagesTests(TestCase):
    """Render every page in Bangla and check digits."""

    @classmethod
    def setUpTestData(cls):
        call_command("seed_reference", verbosity=0)

    def setUp(self):
        cache.clear()
        for patcher in weather():
            patcher.start()
            self.addCleanup(patcher.stop)
        self.farmer, self.buyer, _ = ensure_demo_data(force=True)

    def pages(self) -> dict[str, str]:
        """Every page and HTMX partial, rendered in Bangla."""
        dhaka = District.objects.get(name_en="Dhaka")
        lot = Lot.objects.filter(farmer=self.farmer, status=Lot.Status.LISTED).order_by("pk").first()
        banana = Lot.objects.get(farmer=self.farmer, crop__slug="banana")
        out = {}
        anon = self.client_class()
        out["home"] = anon.get("/")
        out["quick"] = anon.get("/quick/")
        out["quick result"] = anon.get("/quick/", {**QUICK_INITIAL, "district": dhaka.pk}, headers={"HX-Request": "true"})
        out["quick error"] = anon.get("/quick/", {**QUICK_INITIAL, "district": dhaka.pk, "hours": "500"}, headers={"HX-Request": "true"})
        out["login"] = anon.get("/accounts/login/")
        out["register"] = anon.get("/accounts/register/")
        out["register error"] = anon.post("/accounts/register/", {"username": "", "role": "farmer"})
        out["404"] = anon.get("/no-such-page/")

        farmer = self.client_class()
        farmer.force_login(self.farmer)
        out["dashboard"] = farmer.get("/lots/")
        out["lot new"] = farmer.get("/lots/new/")
        out["lot new error"] = farmer.post("/lots/new/", {"quantity_kg": "-5"})
        out["lot detail"] = farmer.get(f"/lots/{banana.pk}/")
        out["lot edit"] = farmer.get(f"/lots/{lot.pk}/edit/")
        plan = {f"{kind}-{field}": str(value) for kind, values in settings.SAMPLE_SALE_OPTIONS.items() for field, value in values.items()}
        out["plan"] = farmer.post(f"/lots/{lot.pk}/plan/", plan, headers={"HX-Request": "true"})
        provider = FakeProvider()
        found = retrieval.RetrievalResult([TOMATO_PASSAGE], retrieval.SEMANTIC, True)
        nothing = retrieval.RetrievalResult([], retrieval.SEMANTIC, False)
        with mock.patch("apps.knowledge.providers.base.providers_in_order", return_value=[provider]), mock.patch(
            "apps.knowledge.translation.providers_in_order", return_value=[provider]
        ):
            with mock.patch("apps.knowledge.answer.retrieve", return_value=found):
                out["advice"] = farmer.post(f"/lots/{lot.pk}/advice/", {"question": "টমেটো কোথায় রাখব?"}, headers={"HX-Request": "true"})
            with mock.patch("apps.knowledge.answer.retrieve", return_value=nothing):
                out["advice not found"] = farmer.post(f"/lots/{lot.pk}/advice/", {"question": "দাম কত?"}, headers={"HX-Request": "true"})
        with mock.patch("apps.knowledge.providers.base.providers_in_order", return_value=[]), mock.patch(
            "apps.knowledge.translation.providers_in_order", return_value=[]
        ), mock.patch("apps.knowledge.answer.retrieve", return_value=found):
            out["advice retrieval only"] = farmer.post(f"/lots/{lot.pk}/advice/", {"question": "storage?"}, headers={"HX-Request": "true"})

        buyer = self.client_class()
        buyer.force_login(self.buyer)
        out["board"] = buyer.get("/market/")
        out["board filtered"] = buyer.get("/market/", {"district": dhaka.pk}, headers={"HX-Request": "true"})
        out["request form"] = buyer.get(f"/market/lots/{lot.pk}/request/")
        out["request error"] = buyer.post(f"/market/lots/{lot.pk}/request/", {"quantity_kg": "999999", "offered_price": "0"})
        out["my requests"] = buyer.get("/market/requests/")
        wrong = {name: r.status_code for name, r in out.items() if r.status_code != (404 if name == "404" else 200)}
        self.assertEqual(wrong, {})
        return {name: response.content.decode() for name, response in out.items()}

    def test_bangla_digits_in_text_only(self):
        problems = []
        for name, html in self.pages().items():
            page = scan(html)
            text = " ".join(page.text)
            for allowed in ALLOWED_ASCII:
                text = text.replace(allowed, "")
            for match in re.finditer(r"\S*[0-9]\S*", text):
                problems.append(f"{name}: ASCII digit in text {match.group()!r}")
            for value in page.code + page.english:
                if BANGLA_DIGIT.search(value):
                    problems.append(f"{name}: Bangla digit in code or English text {value!r}")
        self.assertEqual(problems, [], "\n".join(problems))
