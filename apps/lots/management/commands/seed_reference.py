"""
Seed the 64 districts and the crop reference rows.

Safe to run again: rows are matched on name_en (districts) and slug (crops)
and updated in place.

District coordinates are approximate district headquarters positions, for
weather lookups only. Crop values are from FAO Bulletin 151 Table 5 and
Bulletin 152 Table 2, checked against the pages on 6 Dec 2026.
"""

from decimal import Decimal
from urllib.parse import quote

from django.core.management.base import BaseCommand
from django.db import transaction

from apps.lots.models import Crop, District

FAO_151_TABLE_5 = "https://www.fao.org/4/y4893e/y4893e06.htm"
FAO_152_TABLE_2 = "https://www.fao.org/4/y5431e/y5431e04.htm"

# (name_en, name_bn, division, latitude, longitude, Wikipedia article title)
DISTRICTS = [
    # Dhaka division
    ("Dhaka", "ঢাকা", "Dhaka", "23.8103", "90.4125", "Dhaka_District"),
    ("Gazipur", "গাজীপুর", "Dhaka", "23.9999", "90.4203", "Gazipur_District"),
    ("Narayanganj", "নারায়ণগঞ্জ", "Dhaka", "23.6238", "90.5000", "Narayanganj_District"),
    ("Narsingdi", "নরসিংদী", "Dhaka", "23.9322", "90.7151", "Narsingdi_District"),
    ("Manikganj", "মানিকগঞ্জ", "Dhaka", "23.8617", "90.0003", "Manikganj_District"),
    ("Munshiganj", "মুন্সীগঞ্জ", "Dhaka", "23.5422", "90.5305", "Munshiganj_District"),
    ("Tangail", "টাঙ্গাইল", "Dhaka", "24.2513", "89.9167", "Tangail_District"),
    ("Kishoreganj", "কিশোরগঞ্জ", "Dhaka", "24.4449", "90.7766", "Kishoreganj_District"),
    ("Faridpur", "ফরিদপুর", "Dhaka", "23.6071", "89.8429", "Faridpur_District"),
    ("Gopalganj", "গোপালগঞ্জ", "Dhaka", "23.0050", "89.8266", "Gopalganj_District,_Bangladesh"),
    ("Madaripur", "মাদারীপুর", "Dhaka", "23.1641", "90.1896", "Madaripur_District"),
    ("Rajbari", "রাজবাড়ী", "Dhaka", "23.7574", "89.6445", "Rajbari_District"),
    ("Shariatpur", "শরীয়তপুর", "Dhaka", "23.2423", "90.4348", "Shariatpur_District"),
    # Mymensingh division
    ("Mymensingh", "ময়মনসিংহ", "Mymensingh", "24.7471", "90.4203", "Mymensingh_District"),
    ("Jamalpur", "জামালপুর", "Mymensingh", "24.9375", "89.9372", "Jamalpur_District"),
    ("Netrokona", "নেত্রকোনা", "Mymensingh", "24.8709", "90.7279", "Netrokona_District"),
    ("Sherpur", "শেরপুর", "Mymensingh", "25.0205", "90.0153", "Sherpur_District"),
    # Chattogram division
    ("Chattogram", "চট্টগ্রাম", "Chattogram", "22.3569", "91.7832", "Chittagong_District"),
    ("Cox's Bazar", "কক্সবাজার", "Chattogram", "21.4272", "92.0058", "Cox's_Bazar_District"),
    ("Rangamati", "রাঙ্গামাটি", "Chattogram", "22.6533", "92.1750", "Rangamati_Hill_District"),
    ("Bandarban", "বান্দরবান", "Chattogram", "22.1953", "92.2184", "Bandarban_District"),
    ("Khagrachhari", "খাগড়াছড়ি", "Chattogram", "23.1193", "91.9847", "Khagrachhari_District"),
    ("Feni", "ফেনী", "Chattogram", "23.0159", "91.3976", "Feni_District"),
    ("Noakhali", "নোয়াখালী", "Chattogram", "22.8696", "91.0995", "Noakhali_District"),
    ("Lakshmipur", "লক্ষ্মীপুর", "Chattogram", "22.9447", "90.8282", "Lakshmipur_District"),
    ("Chandpur", "চাঁদপুর", "Chattogram", "23.2333", "90.6713", "Chandpur_District"),
    ("Cumilla", "কুমিল্লা", "Chattogram", "23.4607", "91.1809", "Comilla_District"),
    ("Brahmanbaria", "ব্রাহ্মণবাড়িয়া", "Chattogram", "23.9571", "91.1115", "Brahmanbaria_District"),
    # Rajshahi division
    ("Rajshahi", "রাজশাহী", "Rajshahi", "24.3745", "88.6042", "Rajshahi_District"),
    ("Natore", "নাটোর", "Rajshahi", "24.4206", "89.0003", "Natore_District"),
    ("Naogaon", "নওগাঁ", "Rajshahi", "24.7936", "88.9318", "Naogaon_District"),
    ("Chapainawabganj", "চাঁপাইনবাবগঞ্জ", "Rajshahi", "24.5965", "88.2776", "Chapai_Nawabganj_District"),
    ("Pabna", "পাবনা", "Rajshahi", "24.0064", "89.2372", "Pabna_District"),
    ("Sirajganj", "সিরাজগঞ্জ", "Rajshahi", "24.4534", "89.7007", "Sirajganj_District"),
    ("Bogura", "বগুড়া", "Rajshahi", "24.8465", "89.3773", "Bogra_District"),
    ("Joypurhat", "জয়পুরহাট", "Rajshahi", "25.0968", "89.0227", "Joypurhat_District"),
    # Rangpur division
    ("Rangpur", "রংপুর", "Rangpur", "25.7439", "89.2752", "Rangpur_District"),
    ("Dinajpur", "দিনাজপুর", "Rangpur", "25.6217", "88.6354", "Dinajpur_District"),
    ("Thakurgaon", "ঠাকুরগাঁও", "Rangpur", "26.0337", "88.4617", "Thakurgaon_District"),
    ("Panchagarh", "পঞ্চগড়", "Rangpur", "26.3411", "88.5542", "Panchagarh_District"),
    ("Nilphamari", "নীলফামারী", "Rangpur", "25.9310", "88.8560", "Nilphamari_District"),
    ("Lalmonirhat", "লালমনিরহাট", "Rangpur", "25.9923", "89.2847", "Lalmonirhat_District"),
    ("Kurigram", "কুড়িগ্রাম", "Rangpur", "25.8072", "89.6295", "Kurigram_District"),
    ("Gaibandha", "গাইবান্ধা", "Rangpur", "25.3288", "89.5281", "Gaibandha_District"),
    # Khulna division
    ("Khulna", "খুলনা", "Khulna", "22.8456", "89.5403", "Khulna_District"),
    ("Bagerhat", "বাগেরহাট", "Khulna", "22.6516", "89.7859", "Bagerhat_District"),
    ("Satkhira", "সাতক্ষীরা", "Khulna", "22.7185", "89.0705", "Satkhira_District"),
    ("Jashore", "যশোর", "Khulna", "23.1664", "89.2081", "Jessore_District"),
    ("Narail", "নড়াইল", "Khulna", "23.1725", "89.5127", "Narail_District"),
    ("Magura", "মাগুরা", "Khulna", "23.4855", "89.4198", "Magura_District"),
    ("Jhenaidah", "ঝিনাইদহ", "Khulna", "23.5450", "89.1726", "Jhenaidah_District"),
    ("Kushtia", "কুষ্টিয়া", "Khulna", "23.9013", "89.1204", "Kushtia_District"),
    ("Chuadanga", "চুয়াডাঙ্গা", "Khulna", "23.6402", "88.8418", "Chuadanga_District"),
    ("Meherpur", "মেহেরপুর", "Khulna", "23.7622", "88.6318", "Meherpur_District"),
    # Barishal division
    ("Barishal", "বরিশাল", "Barishal", "22.7010", "90.3535", "Barisal_District"),
    ("Bhola", "ভোলা", "Barishal", "22.6859", "90.6482", "Bhola_District"),
    ("Patuakhali", "পটুয়াখালী", "Barishal", "22.3596", "90.3299", "Patuakhali_District"),
    ("Pirojpur", "পিরোজপুর", "Barishal", "22.5791", "89.9759", "Pirojpur_District"),
    ("Jhalokati", "ঝালকাঠি", "Barishal", "22.6406", "90.1987", "Jhalokati_District"),
    ("Barguna", "বরগুনা", "Barishal", "22.1500", "90.1260", "Barguna_District"),
    # Sylhet division
    ("Sylhet", "সিলেট", "Sylhet", "24.8949", "91.8687", "Sylhet_District"),
    ("Moulvibazar", "মৌলভীবাজার", "Sylhet", "24.4829", "91.7774", "Moulvibazar_District"),
    ("Habiganj", "হবিগঞ্জ", "Sylhet", "24.3745", "91.4155", "Habiganj_District"),
    ("Sunamganj", "সুনামগঞ্জ", "Sylhet", "25.0658", "91.3950", "Sunamganj_District"),
]

# Values as printed in FAO Bulletin 151 Table 5 and Bulletin 152 Table 2.
CROPS = [
    {
        "slug": "tomato-mature-green",
        "name_en": "Tomato",
        "name_bn": "টমেটো (পরিপক্ব সবুজ)",
        "maturity": "mature green",
        "ref_temp_low": "12.5",
        "ref_temp_high": "15",
        "life_days_low": 14,
        "life_days_high": 21,
        "min_safe_temp": "13",
        "note": "Table 5 row 'Tomato (MG)'. Table 2 lists tomato (mature-green) at 13 C.",
    },
    {
        "slug": "tomato-red",
        "name_en": "Tomato",
        "name_bn": "টমেটো (লাল)",
        "maturity": "red",
        "ref_temp_low": "8",
        "ref_temp_high": "10",
        "life_days_low": 8,
        "life_days_high": 10,
        "min_safe_temp": "10",
        "note": "Table 5 row 'Tomato (red)'. Table 2 lists tomato (ripe) at 10 C.",
    },
    {
        "slug": "brinjal",
        "name_en": "Brinjal",
        "name_bn": "বেগুন",
        "maturity": "",
        "ref_temp_low": "8",
        "ref_temp_high": "12",
        "life_days_low": 7,
        "life_days_high": 7,
        "min_safe_temp": "10",
        "note": "Table 5 row 'Eggplant'. Table 2 lists eggplant at 10 C. Another FAO page lists 7 C; the conservative 10 C is used.",
    },
    {
        "slug": "cauliflower",
        "name_en": "Cauliflower",
        "name_bn": "ফুলকপি",
        "maturity": "",
        "ref_temp_low": "0",
        "ref_temp_high": "0",
        "life_days_low": 21,
        "life_days_high": 28,
        "min_safe_temp": None,
        "note": "Not in Table 2, so treated as not chilling sensitive.",
    },
    {
        "slug": "cabbage",
        "name_en": "Cabbage",
        "name_bn": "বাঁধাকপি",
        "maturity": "",
        "ref_temp_low": "0",
        "ref_temp_high": "0",
        "life_days_low": 150,
        "life_days_high": 180,
        "min_safe_temp": None,
        "note": "Cold storage figure from Table 5. Not in Table 2. Ambient results may be implausible; report them to the owner.",
    },
    {
        "slug": "banana",
        "name_en": "Banana",
        "name_bn": "কলা",
        "maturity": "",
        "ref_temp_low": "13",
        "ref_temp_high": "15",
        "life_days_low": 7,
        "life_days_high": 28,
        "min_safe_temp": "13",
        "note": "Table 5 has one combined row 'Banana - Plantain' and no separate dessert banana row. Table 2 lists banana at 13 C (plantain at 10 C).",
    },
    {
        "slug": "papaya",
        "name_en": "Papaya",
        "name_bn": "পেঁপে",
        "maturity": "",
        "ref_temp_low": "7",
        "ref_temp_high": "13",
        "life_days_low": 7,
        "life_days_high": 21,
        "min_safe_temp": "10",
        "note": "Table 2 lists papaya at 10 C. Another FAO page lists 7 C; the conservative 10 C is used.",
    },
]


def wikipedia_url(title: str) -> str:
    """English Wikipedia article URL for a district."""
    return "https://en.wikipedia.org/wiki/" + quote(title, safe="_,")


class Command(BaseCommand):
    """Create or update districts and crops."""

    help = "Seed the 64 districts and the crop reference rows, with a source URL on every row."

    @transaction.atomic
    def handle(self, *args, **options) -> None:
        """Upsert every row and print the counts."""
        for name_en, name_bn, division, lat, lon, title in DISTRICTS:
            District.objects.update_or_create(
                name_en=name_en,
                defaults={
                    "name_bn": name_bn,
                    "division": division,
                    "latitude": Decimal(lat),
                    "longitude": Decimal(lon),
                    "source_url": wikipedia_url(title),
                },
            )
        for row in CROPS:
            values = {k: v for k, v in row.items() if k != "slug"}
            for key in ("ref_temp_low", "ref_temp_high", "min_safe_temp"):
                if values[key] is not None:
                    values[key] = Decimal(values[key])
            values["source_url"] = FAO_151_TABLE_5
            values["min_safe_temp_source_url"] = FAO_152_TABLE_2 if row["min_safe_temp"] is not None else ""
            Crop.objects.update_or_create(slug=row["slug"], defaults=values)
        if options["verbosity"]:
            self.stdout.write(self.style.SUCCESS(f"Seeded {len(DISTRICTS)} districts and {len(CROPS)} crops."))
