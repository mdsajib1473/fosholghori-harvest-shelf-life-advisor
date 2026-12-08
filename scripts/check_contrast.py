"""
Check WCAG contrast for every text and background pair the interface uses.

Colors are read from tailwind.config.js so the check follows the tokens.
Text pairs need 4.5:1 (AA). Non-text pairs (input borders, focus ring,
gauge marker) need 3:1 (WCAG 1.4.11). Exit code 1 if any pair fails.

Run: python scripts/check_contrast.py
"""

import re
import sys
from pathlib import Path

CONFIG = Path(__file__).resolve().parent.parent / "tailwind.config.js"

# (foreground, background, where it is used)
TEXT_PAIRS = [
    ("ink", "paper", "body text"),
    ("ink", "surface", "text on cards, tables, inputs"),
    ("muted", "paper", "secondary text on page"),
    ("muted", "surface", "help text, table headers on white"),
    ("white", "ink", "primary button"),
    ("ink", "surface", "secondary button"),
    ("white", "unsafe", "danger button"),
    ("white", "unsafe-deep", "danger button hover"),
    ("amber-deep", "amber-tint", "step numbers on home"),
    ("amber-deep", "surface", "weather fallback label"),
    ("amber-deep", "amber-tint", "tight badge, warning alert"),
    ("safe-deep", "safe-tint", "safe badge, success alert"),
    ("unsafe-deep", "unsafe-tint", "unsafe badge, error alert"),
    ("unsafe-deep", "paper", "inline field error, required mark"),
    ("unsafe-deep", "surface", "inline field error on white"),
    ("ink", "amber-tint", "selected radio option"),
    ("ink", "line", "text over the used part of the gauge"),
    ("muted", "amber-tint", "muted text on amber tint"),
    ("paper", "ink", "text and links on home deep green bands, outline light button"),
    ("line", "ink", "secondary text on home deep green bands"),
    ("ink", "paper", "light button on deep green bands"),
    ("white", "ink", "selected tab chip"),
]
NON_TEXT_PAIRS = [
    ("muted", "surface", "input border"),
    ("muted", "paper", "input border on page"),
    ("ink", "paper", "focus ring"),
    ("ink", "surface", "focus ring on white, gauge now marker"),
    ("safe", "surface", "gauge window stripes, safe"),
    ("amber", "surface", "gauge window stripes, tight"),
    ("unsafe", "surface", "gauge window stripes, unsafe"),
    ("amber", "amber-tint", "tight badge and warning alert border"),
    ("amber", "paper", "amber border on page"),
    ("amber", "surface", "stat accent border, step number border"),
    ("paper", "ink", "focus ring and outline button border on deep green bands"),
]


def load_colors() -> dict[str, str]:
    """Read flat and nested hex colors from the Tailwind config."""
    text = CONFIG.read_text(encoding="utf-8")
    colors: dict[str, str] = {}
    for name, value in re.findall(r'^\s{6}(\w+): "(#[0-9A-Fa-f]{6})"', text, re.M):
        colors[name] = value
    for name, body in re.findall(r"^\s{6}(\w+): \{([^}]*)\}", text, re.M):
        for key, value in re.findall(r'(\w+): "(#[0-9A-Fa-f]{6})"', body):
            colors[name if key == "DEFAULT" else f"{name}-{key}"] = value
    return colors


def luminance(hex_color: str) -> float:
    """Relative luminance per WCAG 2.x."""
    channels = [int(hex_color[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    linear = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def ratio(fg: str, bg: str) -> float:
    """Contrast ratio between two hex colors."""
    lighter, darker = sorted((luminance(fg), luminance(bg)), reverse=True)
    return (lighter + 0.05) / (darker + 0.05)


def main() -> int:
    """Print a table of results and return 1 if any pair fails."""
    colors = load_colors()
    failed = 0
    for pairs, minimum, kind in ((TEXT_PAIRS, 4.5, "text"), (NON_TEXT_PAIRS, 3.0, "non-text")):
        print(f"{kind} pairs, minimum {minimum}:1")
        for fg, bg, use in pairs:
            value = ratio(colors[fg], colors[bg])
            status = "pass" if value >= minimum else "FAIL"
            failed += status == "FAIL"
            print(f"  {status}  {value:5.2f}  {fg} {colors[fg]} on {bg} {colors[bg]}  ({use})")
    print("All pairs pass." if not failed else f"{failed} pair(s) fail.")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
