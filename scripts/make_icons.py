"""
Generate the nav logo and the favicons from the logo source image.

The source, static/img/fosholghori-logo-source.png (1240 x 1269 px), is never
modified. A square is cropped around the fern, keeping the dark green
background, and scaled down with Lanczos resampling. Needs Pillow, which is
not a runtime dependency: pip install Pillow.

Run: python scripts/make_icons.py
"""

from pathlib import Path

from PIL import Image

IMG = Path(__file__).resolve().parent.parent / "static" / "img"
SOURCE = IMG / "fosholghori-logo-source.png"
# Square crop (left, top, right, bottom): 1160 px centred on the fern, whose
# bounding box in the source is x 332 to 902, y 112 to 1110.
CROP = (37, 31, 1197, 1191)


def square() -> Image.Image:
    """Return the cropped square from the source, in RGB."""
    with Image.open(SOURCE) as source:
        return source.convert("RGB").crop(CROP)


def save_png(image: Image.Image, size: int, name: str) -> None:
    """Scale the square to size x size and save an optimised PNG."""
    image.resize((size, size), Image.LANCZOS).save(IMG / name, optimize=True)


def main() -> None:
    """Write every derived icon next to the source."""
    image = square()
    save_png(image, 80, "logo-80.png")  # nav logo, shown at 40 px on 2x screens
    save_png(image, 180, "apple-touch-icon.png")
    save_png(image, 192, "icon-192.png")
    save_png(image, 512, "icon-512.png")
    image.resize((256, 256), Image.LANCZOS).save(IMG / "favicon.ico", sizes=[(16, 16), (32, 32), (48, 48)])
    for name in ("logo-80.png", "apple-touch-icon.png", "icon-192.png", "icon-512.png", "favicon.ico"):
        print(f"{name}: {(IMG / name).stat().st_size} bytes")


if __name__ == "__main__":
    main()
