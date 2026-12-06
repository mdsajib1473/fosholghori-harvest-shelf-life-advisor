"""
Dictionary based interface strings in Bangla (bn) and English (en).

Bangla is the default. Every key must exist in both languages; a test
enforces it. Placeholders use str.format names, for example {low}.
"""

from django.conf import settings
from django.http import HttpRequest

LANGUAGES = ("bn", "en")

BN_DIGITS = str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")

STRINGS: dict[str, dict[str, str]] = {
    # Site and navigation
    "site_name": {"bn": "ফসলঘড়ি", "en": "FosholGhori"},
    "site_tagline": {"bn": "তোলা ফসল কত সময় ভালো থাকবে, তা জানুন।", "en": "Know how long your harvested produce will stay good."},
    "skip_to_content": {"bn": "মূল অংশে যান", "en": "Skip to main content"},
    "nav_main": {"bn": "প্রধান মেনু", "en": "Main menu"},
    "nav_menu": {"bn": "মেনু", "en": "Menu"},
    "nav_home": {"bn": "হোম", "en": "Home"},
    "nav_login": {"bn": "লগইন", "en": "Log in"},
    "nav_register": {"bn": "নিবন্ধন", "en": "Register"},
    "nav_logout": {"bn": "লগআউট", "en": "Log out"},
    "nav_styleguide": {"bn": "স্টাইলগাইড", "en": "Style guide"},
    "signed_in_as": {"bn": "লগইন করেছেন: {name}", "en": "Signed in as {name}"},
    "lang_switch_to": {"bn": "English", "en": "বাংলা"},
    "lang_toggle_aria": {"bn": "ভাষা বদলে English করুন", "en": "Switch language to Bangla"},
    "footer_for": {"bn": "বাংলাদেশের কৃষক ও ক্রেতাদের জন্য।", "en": "For farmers and buyers in Bangladesh."},
    # Home
    "home_title": {"bn": "তোলা ফসল, ঠিক সময়ে বিক্রি", "en": "Sell harvested produce at the right time"},
    "home_intro": {
        "bn": "ফসল তোলার পর সময় কম। ফসলঘড়ি আবহাওয়া দেখে বলবে, আপনার ফসল আর কত সময় ভালো থাকবে।",
        "en": "After harvest, time is short. FosholGhori will read the weather and tell you how long your produce stays good.",
    },
    "home_how": {"bn": "কীভাবে কাজ করে", "en": "How it works"},
    "home_step1": {"bn": "ফসলের ধরন, ওজন আর তোলার সময় দিন।", "en": "Enter the crop, the weight and the harvest time."},
    "home_step2": {"bn": "বাকি সময় দেখুন, কম থেকে বেশি একটি সীমায়।", "en": "See the time left as a range, from low to high."},
    "home_step3": {
        "bn": "কাছের বাজার, দূরের বাজার আর রেখে দেওয়ার হিসাব টাকায় মিলিয়ে দেখুন।",
        "en": "Compare the nearby market, a farther market and holding, in taka.",
    },
    "home_step4": {"bn": "ক্রেতারা জরুরি লট আগে দেখেন।", "en": "Buyers see the most urgent lots first."},
    "home_crops_title": {"bn": "যে ফসলগুলো ধরা আছে", "en": "Crops covered"},
    "home_crops_list": {
        "bn": "টমেটো, বেগুন, ফুলকপি, বাঁধাকপি, কলা, পেঁপে",
        "en": "Tomato, brinjal, cauliflower, cabbage, banana, papaya",
    },
    "home_status_note": {
        "bn": "এই সংস্করণে নিবন্ধন আর লগইন চালু আছে। সময়ের অনুমান আর বাজার তুলনা পরের ধাপে আসবে।",
        "en": "This version has registration and login. Time estimates and market comparison come next.",
    },
    "home_cta_register": {"bn": "বিনামূল্যে নিবন্ধন করুন", "en": "Register for free"},
    "home_cta_login": {"bn": "আগে থেকে অ্যাকাউন্ট আছে? লগইন করুন", "en": "Already have an account? Log in"},
    "home_welcome": {"bn": "স্বাগতম, {name}।", "en": "Welcome, {name}."},
    # Accounts
    "login_title": {"bn": "লগইন", "en": "Log in"},
    "login_intro": {"bn": "আপনার ব্যবহারকারী নাম আর পাসওয়ার্ড দিন।", "en": "Enter your username and password."},
    "login_submit": {"bn": "লগইন করুন", "en": "Log in"},
    "login_error": {"bn": "ব্যবহারকারী নাম বা পাসওয়ার্ড মেলেনি।", "en": "The username or password did not match."},
    "login_no_account": {"bn": "অ্যাকাউন্ট নেই? নিবন্ধন করুন", "en": "No account? Register"},
    "register_title": {"bn": "নিবন্ধন", "en": "Register"},
    "register_intro": {
        "bn": "আপনি কৃষক না ক্রেতা, তা বেছে নিন। অনুরোধ গ্রহণের পরেই কেবল অন্য পক্ষ আপনার ফোন নম্বর দেখবে।",
        "en": "Choose farmer or buyer. The other side sees your phone number only after a request is accepted.",
    },
    "register_submit": {"bn": "নিবন্ধন করুন", "en": "Register"},
    "register_have_account": {"bn": "আগে থেকে অ্যাকাউন্ট আছে? লগইন করুন", "en": "Already have an account? Log in"},
    "msg_registered": {"bn": "নিবন্ধন হয়েছে। স্বাগতম।", "en": "You are registered. Welcome."},
    "msg_logged_out": {"bn": "আপনি লগআউট করেছেন।", "en": "You have logged out."},
    "field_username": {"bn": "ব্যবহারকারী নাম", "en": "Username"},
    "help_username": {"bn": "ইংরেজি অক্ষর, সংখ্যা বা @ . + - _", "en": "Letters, digits or @ . + - _"},
    "field_password": {"bn": "পাসওয়ার্ড", "en": "Password"},
    "help_password": {"bn": "কমপক্ষে ৮ অক্ষর। শুধু সংখ্যা দিলে হবে না।", "en": "At least 8 characters. Not only digits."},
    "field_password2": {"bn": "আবার পাসওয়ার্ড", "en": "Password again"},
    "field_role": {"bn": "আপনি কে?", "en": "You are a"},
    "role_farmer": {"bn": "কৃষক", "en": "Farmer"},
    "role_buyer": {"bn": "ক্রেতা", "en": "Buyer"},
    "field_district": {"bn": "জেলা", "en": "District"},
    "choose_district": {"bn": "জেলা বেছে নিন", "en": "Choose a district"},
    "field_phone": {"bn": "মোবাইল নম্বর", "en": "Mobile number"},
    "help_phone": {"bn": "১১ অঙ্ক, যেমন 01712345678", "en": "11 digits, for example 01712345678"},
    "err_phone": {
        "bn": "১১ অঙ্কের বাংলাদেশি মোবাইল নম্বর দিন, যেমন 01712345678।",
        "en": "Enter an 11 digit Bangladeshi mobile number, for example 01712345678.",
    },
    "err_required": {"bn": "এই ঘরটি পূরণ করুন।", "en": "Please fill in this field."},
    # Shared result text
    "sample": {"bn": "নমুনা", "en": "Sample"},
    "disclaimer": {
        "bn": "এটি কৃত্রিম বুদ্ধিমত্তা-নির্ভর অনুমান ও পরামর্শ, কোনো নিশ্চয়তা নয়। উল্লিখিত উৎস বা স্থানীয় কৃষি সম্প্রসারণ কর্মকর্তার কাছ থেকে যাচাই করে নিন।",
        "en": "This is an AI-generated estimate and advice, not a guarantee. Verify with the cited sources or your local agriculture extension officer.",
    },
    "risk_label": {"bn": "ঝুঁকি", "en": "Risk"},
    "risk_safe": {"bn": "নিরাপদ", "en": "Safe"},
    "risk_tight": {"bn": "সময় কম", "en": "Tight"},
    "risk_unsafe": {"bn": "ঝুঁকিপূর্ণ", "en": "Unsafe"},
    "countdown_hours": {"bn": "{low} থেকে {high} ঘণ্টা বাকি", "en": "{low} to {high} hours left"},
    "hours_short": {"bn": "{n} ঘণ্টা", "en": "{n} h"},
    "gauge_used": {"bn": "পার হয়েছে", "en": "Used"},
    "gauge_now": {"bn": "এখন", "en": "Now"},
    "gauge_range": {"bn": "নষ্ট হওয়ার সম্ভাব্য সময়", "en": "Likely spoilage window"},
    "gauge_left": {"bn": "নিশ্চিত বাকি", "en": "Surely left"},
    "gauge_sr": {
        "bn": "তোলার পর {elapsed} ঘণ্টা পার হয়েছে। আরও {low} থেকে {high} ঘণ্টা ভালো থাকতে পারে। ঝুঁকি: {risk}।",
        "en": "{elapsed} hours have passed since harvest. It may stay good for {low} to {high} more hours. Risk: {risk}.",
    },
    "gauge_sample_caption": {
        "bn": "লাল টমেটো, সারাক্ষণ ২৫ ডিগ্রি সেলসিয়াস।",
        "en": "Red tomato at a constant 25 C.",
    },
    # Style guide sample content
    "sg_title": {"bn": "স্টাইলগাইড", "en": "Style guide"},
    "sg_intro": {"bn": "সব উপাদান এক পাতায়। শুধু ডেভেলপমেন্টে দেখা যায়।", "en": "Every component on one page. Visible in development only."},
    "sg_buttons": {"bn": "বোতাম", "en": "Buttons"},
    "sg_forms": {"bn": "ফর্ম", "en": "Forms"},
    "sg_alerts": {"bn": "বার্তা", "en": "Alerts"},
    "sg_badges": {"bn": "ব্যাজ", "en": "Badges"},
    "sg_gauge": {"bn": "শেলফ লাইফ গেজ", "en": "Shelf life gauge"},
    "sg_table": {"bn": "তালিকা", "en": "Data table"},
    "sg_empty": {"bn": "খালি অবস্থা", "en": "Empty state"},
    "sg_header": {"bn": "পাতার শিরোনাম", "en": "Page header"},
    "btn_save": {"bn": "সংরক্ষণ করুন", "en": "Save"},
    "btn_cancel": {"bn": "বাতিল", "en": "Cancel"},
    "btn_delete": {"bn": "মুছে ফেলুন", "en": "Delete"},
    "field_crop": {"bn": "ফসল", "en": "Crop"},
    "field_quantity": {"bn": "পরিমাণ (কেজি)", "en": "Quantity (kg)"},
    "alert_info_sample": {"bn": "আবহাওয়ার তথ্য প্রতি ঘণ্টায় হালনাগাদ হয়।", "en": "Weather data refreshes every hour."},
    "alert_success_sample": {"bn": "লট সংরক্ষণ হয়েছে।", "en": "Lot saved."},
    "alert_warning_sample": {
        "bn": "পূর্বাভাস পাওয়া যায়নি। মৌসুমি গড় তাপমাত্রা ধরা হয়েছে।",
        "en": "Forecast unavailable. The seasonal average temperature is used.",
    },
    "alert_error_sample": {"bn": "সংরক্ষণ করা যায়নি। আবার চেষ্টা করুন।", "en": "Could not save. Please try again."},
    "table_caption_sample": {"bn": "নমুনা বাজার তুলনা", "en": "Sample market comparison"},
    "col_market": {"bn": "বাজার", "en": "Market"},
    "col_price": {"bn": "দাম (টাকা/কেজি)", "en": "Price (taka/kg)"},
    "col_travel": {"bn": "যাতায়াত (ঘণ্টা)", "en": "Travel (hours)"},
    "col_net": {"bn": "নিট (টাকা)", "en": "Net (taka)"},
    "mkt_local": {"bn": "স্থানীয় হাট (নমুনা)", "en": "Local market (sample)"},
    "mkt_city": {"bn": "শহরের পাইকারি বাজার (নমুনা)", "en": "City wholesale market (sample)"},
    "empty_title": {"bn": "এখনো কোনো লট নেই", "en": "No lots yet"},
    "empty_text": {"bn": "নতুন লট যোগ করলে এখানে দেখা যাবে।", "en": "Lots you add will appear here."},
    "ph_title": {"bn": "আমার লট", "en": "My lots"},
    "ph_subtitle": {"bn": "সবচেয়ে জরুরি লট সবার উপরে।", "en": "The most urgent lot is at the top."},
    "ph_action": {"bn": "নতুন লট", "en": "New lot"},
}


def get_lang(request: HttpRequest | None) -> str:
    """Return the interface language from the cookie, defaulting to Bangla."""
    if request is None:
        return settings.FG_DEFAULT_LANG
    lang = request.COOKIES.get(settings.FG_LANG_COOKIE, settings.FG_DEFAULT_LANG)
    return lang if lang in LANGUAGES else settings.FG_DEFAULT_LANG


def to_lang_digits(value: object, lang: str) -> str:
    """Render a value as text, with Bangla digits when the language is bn."""
    text = str(value)
    return text.translate(BN_DIGITS) if lang == "bn" else text


def translate(key: str, lang: str, **params: object) -> str:
    """Look up a string and fill its placeholders, localizing digits in the values."""
    text = STRINGS[key][lang]
    if params:
        text = text.format(**{name: to_lang_digits(value, lang) for name, value in params.items()})
    return text
