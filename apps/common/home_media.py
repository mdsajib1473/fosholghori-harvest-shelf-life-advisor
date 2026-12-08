"""
Home page photos: file, size and credit for each one.

The files in static/img/home/ are Wikimedia Commons' own 1920 px renditions,
used exactly as downloaded (never resized or recompressed here). The credit
fields feed the page footer; README.md lists the same credits.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Photo:
    """One home page photo with its pixel size and its Commons credit."""

    file: str
    width: int
    height: int
    alt_key: str
    title: str
    author: str
    licence: str
    licence_url: str
    source_url: str


CC_BY_SA_3 = ("CC BY-SA 3.0", "https://creativecommons.org/licenses/by-sa/3.0/")
CC_BY_SA_4 = ("CC BY-SA 4.0", "https://creativecommons.org/licenses/by-sa/4.0/")
CC_BY_4 = ("CC BY 4.0", "https://creativecommons.org/licenses/by/4.0/")


def _photo(file: str, size: tuple[int, int], alt_key: str, title: str, author: str, licence: tuple[str, str], page: str) -> Photo:
    """Build a Photo from compact arguments."""
    return Photo(file, size[0], size[1], alt_key, title, author, licence[0], licence[1], "https://commons.wikimedia.org/wiki/File:" + page)


PHOTOS = {
    "tomatoes": _photo("tomatoes.jpg", (1920, 1280), "photo_tomatoes", "Bangladeshi Tomato", "Jubair Bin Iqbal", CC_BY_SA_4, "Bangladeshi_Tomato.jpg"),
    "paddy": _photo("paddy-path.jpg", (1920, 1280), "photo_paddy", "Rural Paddy Field Path Bangladesh", "Ramim Hosain", CC_BY_4, "Rural_Paddy_Field_Path_Bangladesh.jpg"),
    "kanaighat": _photo("kanaighat-market.jpg", (1920, 1280), "photo_kanaighat", "Kanaighat Vegetable Market", "Ayman Nakib Badhan", CC_BY_SA_4, "Kanaighat_Vegetable_Market.jpg"),
    "brinjal": _photo("brinjal-market.jpg", (1920, 1440), "photo_brinjal", "Brinjal of Bangladesh (1)", "Salim_Khandoker", CC_BY_SA_3, "Brinjal_of_Bangladesh_(1).jpg"),
    "gourd": _photo("gourd-market.jpg", (1920, 2560), "photo_gourd", "Vegetables market in Dhaka", "NahidSultan", CC_BY_SA_3, "Vegetables_market_in_Dhaka.jpg"),
    "harvest_boat": _photo("winter-harvest-boat.jpg", (1920, 1280), "photo_harvest_boat", "Winter Harvest!", "Ayman Nakib Badhan", CC_BY_SA_4, "Winter_Harvest!.jpg"),
}
