"""
Photos: file, size and credit for each one.

PHOTOS are the home page photos: Wikimedia Commons' own 1920 px renditions in
static/img/home/. CROP_PHOTOS hold one photo per crop profile, keyed by crop
slug: Commons' own 960 px renditions in static/img/crops/ (Commons no longer
serves 800 px). All are used exactly as downloaded (never resized or
recompressed here). The credit fields feed the page footer; docs/CREDITS.md lists
the same credits.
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

    @property
    def title_lang(self) -> str:
        """Language of the Commons title: bn when it contains Bangla letters, else en."""
        return "bn" if any("ঀ" <= ch <= "৿" for ch in self.title) else "en"


CC_BY_SA_3 = ("CC BY-SA 3.0", "https://creativecommons.org/licenses/by-sa/3.0/")
CC_BY_SA_4 = ("CC BY-SA 4.0", "https://creativecommons.org/licenses/by-sa/4.0/")
CC_BY_4 = ("CC BY 4.0", "https://creativecommons.org/licenses/by/4.0/")
PD_SELF = ("Public domain", "https://commons.wikimedia.org/wiki/Template:PD-self")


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

CROP_PHOTOS = {
    "tomato-mature-green": _photo("tomato-green.jpg", (960, 720), "photo_crop_tomato_green", "কাঁচা টমেটো", "Rocky Masum", CC_BY_SA_4, "কাঁচা_টমেটো.jpg"),
    "tomato-red": _photo("tomato-red.jpg", (960, 640), "photo_crop_tomato_red", "Bangladeshi Tomato", "Jubair Bin Iqbal", CC_BY_SA_4, "Bangladeshi_Tomato.jpg"),
    "brinjal": _photo("brinjal.jpg", (960, 720), "photo_crop_brinjal", "Brinjal of Bangladesh (1)", "Salim_Khandoker", CC_BY_SA_3, "Brinjal_of_Bangladesh_(1).jpg"),
    "cabbage": _photo("cabbage.jpg", (960, 824), "photo_crop_cabbage", "Brassica oleracea 2011 G1", "George Chernilevsky", PD_SELF, "Brassica_oleracea_2011_G1.jpg"),
    "cauliflower": _photo("cauliflower.jpg", (960, 1129), "photo_crop_cauliflower", "Cauliflower2", "Luta68", CC_BY_4, "Cauliflower2.jpg"),
    "banana": _photo("banana.jpg", (960, 720), "photo_crop_banana", "সবরী কলা", "Sd Raihan", CC_BY_SA_4, "সবরী_কলা.jpg"),
    "papaya": _photo("papaya.jpg", (960, 720), "photo_crop_papaya", "Papaya 1 Bangladesh", "Salim_Khandoker", CC_BY_SA_3, "Papaya_1_Bangladesh_.jpg"),
}


def all_credits() -> list[Photo]:
    """Every photo credit once, home photos first; a Commons file used twice is listed once."""
    seen, out = set(), []
    for photo in [*PHOTOS.values(), *CROP_PHOTOS.values()]:
        if photo.source_url not in seen:
            seen.add(photo.source_url)
            out.append(photo)
    return out
