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
    "home_title": {"bn": "তোলা ফসল আর কত সময় ভালো থাকবে, আগেই জানুন", "en": "Know how long your harvest will stay good"},
    "home_hero_text": {
        "bn": "ফসল, জেলা আর তোলার পর কত ঘণ্টা হলো, তা দিন। আবহাওয়া দেখে ফসলঘড়ি বলবে আর কত সময় হাতে আছে।",
        "en": "Enter the crop, the district and the hours since harvest. FosholGhori reads the weather and shows how much time you have left.",
    },
    "home_cta_quick": {"bn": "এখনই হিসাব দেখুন", "en": "Check now"},
    "home_cta_register": {"bn": "বিনামূল্যে নিবন্ধন করুন", "en": "Register for free"},
    "home_welcome": {"bn": "স্বাগতম, {name}।", "en": "Welcome, {name}."},
    "home_hero_gauge_title": {"bn": "উদাহরণ", "en": "Example"},
    "home_hero_gauge_caption": {
        "bn": "লাল টমেটো, তোলার পর {hours} ঘণ্টা, সারাক্ষণ ২৫ ডিগ্রি সেলসিয়াস। হিসাবটি আসল ইঞ্জিনের, আবহাওয়াটি নমুনা।",
        "en": "Red tomato, {hours} hours after harvest, at a constant 25 C. The figures come from the real engine; the weather is a sample.",
    },
    "home_stats_title": {"bn": "কিছু তথ্য", "en": "Facts"},
    "stat_loss_value": {"bn": "১৭ থেকে ৩২%", "en": "17 to 32%"},
    "stat_loss_label": {
        "bn": "বাংলাদেশে ফল ও সবজির ফসল-পরবর্তী ক্ষতি, FAO-র হিসাবে",
        "en": "Post-harvest loss of fruit and vegetables in Bangladesh, by FAO figures",
    },
    "stat_loss_source": {"bn": "উৎস: FAO-র হিসাব, The Business Standard-এ প্রকাশিত", "en": "Source: FAO figures reported by The Business Standard"},
    "stat_crops_label": {"bn": "ফসলের ধরন (টমেটোর দুই অবস্থাসহ)", "en": "Crop profiles (tomato at two maturities)"},
    "stat_crops_source": {"bn": "উৎস: FAO Bulletin 151, টেবিল ৫", "en": "Source: FAO Bulletin 151, Table 5"},
    "stat_districts_label": {"bn": "জেলা, প্রতিটির নিজের আবহাওয়া", "en": "Districts, each with its own weather"},
    "stat_districts_source": {"bn": "উৎস: বাংলাদেশের জেলার তালিকা, Wikipedia", "en": "Source: list of districts of Bangladesh, Wikipedia"},
    "home_how": {"bn": "কীভাবে কাজ করে", "en": "How it works"},
    "home_step1_title": {"bn": "ফসলের তথ্য দিন", "en": "Enter the crop"},
    "home_step1": {
        "bn": "কোন ফসল, তোলার পর কত ঘণ্টা, কোন জেলা আর কোথায় রাখা আছে।",
        "en": "Which crop, hours since harvest, which district and where it is kept.",
    },
    "home_step2_title": {"bn": "আবহাওয়া মিলিয়ে হিসাব", "en": "Weather is applied"},
    "home_step2": {
        "bn": "জেলার প্রতি ঘণ্টার তাপমাত্রা আর FAO-র সংরক্ষণ তালিকা দিয়ে হিসাব হয়।",
        "en": "The district's hourly temperature and the FAO storage tables drive the calculation.",
    },
    "home_step3_title": {"bn": "বাকি সময় দেখুন", "en": "See the time left"},
    "home_step3": {
        "bn": "কম থেকে বেশি একটি সময়সীমা আর ঝুঁকি দেখুন, তারপর বিক্রির সিদ্ধান্ত নিন।",
        "en": "See a low to high range and the risk, then decide when to sell.",
    },
    "home_trust_title": {"bn": "যেসব উৎস ব্যবহার করি", "en": "Sources we use"},
    "trust_fao": {"bn": "সংরক্ষণ তাপমাত্রা ও আয়ুর তালিকা", "en": "Storage temperature and life tables"},
    "trust_openmeteo": {"bn": "জেলার প্রতি ঘণ্টার আবহাওয়া", "en": "Hourly weather per district"},
    "trust_bari": {"bn": "ফসল-পরবর্তী প্রযুক্তির প্রতিবেদন, উৎসসহ পরামর্শের জন্য (আসছে)", "en": "Post-harvest technology report, for cited advice (coming)"},
    # Quick check
    "nav_quick": {"bn": "দ্রুত হিসাব", "en": "Quick check"},
    "quick_title": {"bn": "ফসল কত সময় ভালো থাকবে?", "en": "How long will your produce stay good?"},
    "quick_intro": {
        "bn": "লগইন লাগবে না। ফসল, তোলার পর কত ঘণ্টা, জেলা আর কোথায় রাখছেন, তা দিন।",
        "en": "No login needed. Enter the crop, hours since harvest, district and where it is kept.",
    },
    "quick_submit": {"bn": "হিসাব দেখুন", "en": "Check"},
    "quick_result_title": {"bn": "ফলাফল: {crop}, {district}", "en": "Result: {crop}, {district}"},
    "quick_remaining": {
        "bn": "আরও {low} থেকে {high} ঘণ্টা ভালো থাকতে পারে (প্রায় {low_days} থেকে {high_days} দিন)।",
        "en": "It may stay good for {low} to {high} more hours (about {low_days} to {high_days} days).",
    },
    "quick_spoiled": {
        "bn": "এই হিসাবে ফসলের ভালো থাকার সময় শেষ। বিক্রি বা খাওয়ার আগে নিজে দেখে নিন।",
        "en": "By this estimate the produce has reached the end of its life. Check it yourself before selling or eating.",
    },
    "field_maturity": {"bn": "পাকার অবস্থা", "en": "Maturity"},
    "maturity_green": {"bn": "পরিপক্ব সবুজ", "en": "Mature green"},
    "maturity_red": {"bn": "লাল (পাকা)", "en": "Red (ripe)"},
    "field_hours": {"bn": "তোলার পর কত ঘণ্টা", "en": "Hours since harvest"},
    "help_hours": {"bn": "০ থেকে {max} এর মধ্যে", "en": "From 0 to {max}"},
    "err_hours": {"bn": "০ থেকে {max} এর মধ্যে একটি পূর্ণ সংখ্যা দিন।", "en": "Enter a whole number from 0 to {max}."},
    "field_storage": {"bn": "কোথায় রাখা আছে", "en": "Where it is kept"},
    "storage_shade": {"bn": "ছায়ায় ({offset} ডিগ্রি)", "en": "Shade ({offset} C)"},
    "storage_open_sun": {"bn": "খোলা রোদে ({offset} ডিগ্রি)", "en": "Open sun ({offset} C)"},
    "storage_closed_vehicle": {"bn": "বন্ধ গাড়িতে ({offset} ডিগ্রি)", "en": "Closed vehicle ({offset} C)"},
    "storage_assumption": {
        "bn": "রাখার জায়গার জন্য বাতাসের তাপমাত্রার সাথে {offset} ডিগ্রি যোগ করা হয়েছে। এটি অনুমান, মাপা মান নয়।",
        "en": "{offset} C is added to the air temperature for where it is kept. This is an assumption, not a measured value.",
    },
    "weather_label": {"bn": "আবহাওয়ার উৎস", "en": "Weather source"},
    "weather_forecast": {
        "bn": "পূর্বাভাস: {district} জেলার প্রতি ঘণ্টার তাপমাত্রা (গত {past} দিন ও আগামী {days} দিন)।",
        "en": "Forecast: hourly temperature for {district} district (past {past} days and next {days} days).",
    },
    "weather_fallback": {
        "bn": "বিকল্প: পূর্বাভাস পাওয়া যায়নি। {division} বিভাগের মৌসুমি গড় তাপমাত্রা (২০১৫ থেকে ২০২৪) ধরা হয়েছে।",
        "en": "Fallback: the forecast was unavailable. The seasonal average for {division} division (2015 to 2024) is used.",
    },
    "attribution_openmeteo": {"bn": "আবহাওয়ার তথ্য: Open-Meteo.com", "en": "Weather data by Open-Meteo.com"},
    "attribution_licence": {"bn": "লাইসেন্স CC BY 4.0", "en": "Licence CC BY 4.0"},
    "attribution_seasonal": {
        "bn": "মৌসুমি গড় আমরা Open-Meteo-র ঐতিহাসিক তথ্য (ERA5, Copernicus) থেকে মাসভিত্তিক গড় করে বানিয়েছি।",
        "en": "Seasonal averages are monthly means we computed from Open-Meteo historical data (ERA5, Copernicus).",
    },
    "warn_chilling": {
        "bn": "এই ফসলের নিরাপদ সর্বনিম্ন তাপমাত্রা {min} ডিগ্রি সেলসিয়াস। এর নিচে ঠান্ডায় ক্ষতি হতে পারে, তাই ঠান্ডা সময়ে আয়ু বাড়ানো হয়নি।",
        "en": "The lowest safe temperature for this crop is {min} C. Below it chilling injury can occur, so cold hours do not extend life here.",
    },
    "note_cabbage": {
        "bn": "সতর্কতা: বাঁধাকপির FAO আয়ু (১৫০ থেকে ১৮০ দিন) হিমাগারের হিসাব। সাধারণ তাপমাত্রায় এই অনুমান সম্ভবত বেশি লম্বা। নিজে দেখে সিদ্ধান্ত নিন।",
        "en": "Caution: the FAO life for cabbage (150 to 180 days) is a cold storage figure. At ordinary temperatures this estimate is probably too long. Check the produce yourself.",
    },
    "warn_clamped": {
        "bn": "কিছু ঘণ্টার তাপমাত্রা ০ থেকে ৪০ ডিগ্রির বাইরে ছিল। হিসাবে কাছের সীমাটি ধরা হয়েছে।",
        "en": "Some hours were outside 0 to 40 C. The nearest limit was used.",
    },
    "method_title": {"bn": "হিসাবের পদ্ধতি ও সীমা", "en": "Method and limits"},
    "method_rate": {
        "bn": "তাপমাত্রা বাড়লে ফসল দ্রুত নষ্ট হয়। এই হার FAO Bulletin 152, টেবিল ১ থেকে নেওয়া। টেবিলটি ঠান্ডায় ক্ষতি হয় না এমন ফসলের জন্য, তাই এখানে এটি আনুমানিক।",
        "en": "Produce spoils faster when it is warmer. The rate comes from FAO Bulletin 152, Table 1. That table is for produce that is not chilling sensitive, so here it is an approximation.",
    },
    "method_crop": {
        "bn": "এই ফসল {ref_low} থেকে {ref_high} ডিগ্রিতে {life_low} থেকে {life_high} দিন ভালো থাকে (FAO Bulletin 151, টেবিল ৫)। কম সংখ্যাটি কম আয়ু ধরে, বেশি সংখ্যাটি বেশি আয়ু ধরে।",
        "en": "This crop keeps {life_low} to {life_high} days at {ref_low} to {ref_high} C (FAO Bulletin 151, Table 5). The low figure uses the shorter life, the high figure the longer one.",
    },
    "method_risk": {
        "bn": "ঝুঁকি কম আয়ু ধরে: আয়ুর {tight}% এর কম গেলে নিরাপদ, {tight}% থেকে {unsafe}% সময় কম, {unsafe}% এর বেশি ঝুঁকিপূর্ণ। এই সীমাগুলো আমাদের নকশার সিদ্ধান্ত।",
        "en": "Risk uses the shorter life: under {tight}% of life used is Safe, {tight}% to {unsafe}% is Tight, over {unsafe}% is Unsafe. These limits are design choices.",
    },
    "method_offsets": {
        "bn": "রাখার জায়গার জন্য যোগ: ছায়া {shade}, খোলা রোদ {sun}, বন্ধ গাড়ি {vehicle} ডিগ্রি। এগুলো অনুমান।",
        "en": "Added for where it is kept: shade {shade}, open sun {sun}, closed vehicle {vehicle} C. These are assumptions.",
    },
    "method_limits": {
        "bn": "যা ধরা হয়নি: আর্দ্রতা, জাত, আঘাত, রোগ, ইথিলিন। পূর্বাভাসের পরের সময়ে শেষ পূর্ণ দিনটি আবার ধরা হয়েছে।",
        "en": "Not modelled: humidity, variety, damage, disease, ethylene. Beyond the forecast, the last full day is repeated.",
    },
    "method_sources": {"bn": "উৎস", "en": "Sources"},
    "source_fao_151": {"bn": "FAO Bulletin 151, টেবিল ৫ (সংরক্ষণ তাপমাত্রা ও আয়ু)", "en": "FAO Bulletin 151, Table 5 (storage temperature and life)"},
    "source_fao_152": {"bn": "FAO Bulletin 152, টেবিল ১ ও ২ (পচনের হার, নিরাপদ তাপমাত্রা)", "en": "FAO Bulletin 152, Tables 1 and 2 (spoilage rate, safe temperature)"},
    "div_Barishal": {"bn": "বরিশাল", "en": "Barishal"},
    "div_Chattogram": {"bn": "চট্টগ্রাম", "en": "Chattogram"},
    "div_Dhaka": {"bn": "ঢাকা", "en": "Dhaka"},
    "div_Khulna": {"bn": "খুলনা", "en": "Khulna"},
    "div_Mymensingh": {"bn": "ময়মনসিংহ", "en": "Mymensingh"},
    "div_Rajshahi": {"bn": "রাজশাহী", "en": "Rajshahi"},
    "div_Rangpur": {"bn": "রংপুর", "en": "Rangpur"},
    "div_Sylhet": {"bn": "সিলেট", "en": "Sylhet"},
    # Footer
    "footer_sources": {"bn": "উৎস", "en": "Sources"},
    "footer_licence": {"bn": "সোর্স কোড MIT লাইসেন্সে।", "en": "Source code under the MIT licence."},
    "footer_noncommercial": {"bn": "অবাণিজ্যিক প্রতিযোগিতা প্রকল্প।", "en": "A non commercial competition project."},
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
    "sg_stat": {"bn": "তথ্য ও উৎস", "en": "Stat with source"},
    "sg_step": {"bn": "ধাপ", "en": "Step"},
    "sg_chips": {"bn": "ফসল বাছাইয়ের চিপ", "en": "Crop chips"},
    "sg_lang_toggle": {"bn": "ভাষা বদল", "en": "Language toggle"},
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
