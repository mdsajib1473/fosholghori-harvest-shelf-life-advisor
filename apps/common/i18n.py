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
    "logo_alt": {"bn": "ফসলঘড়ি লোগো, সবুজ পাতা", "en": "FosholGhori logo, a green leaf"},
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
    "stat_crops_source": {"bn": "উৎস: FAO বুলেটিন ১৫১, টেবিল ৫", "en": "Source: FAO Bulletin 151, Table 5"},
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
    "stat_bau_value": {"bn": "২৩.৬ থেকে ৪৩.৫%", "en": "23.6 to 43.5%"},
    "stat_bau_label": {
        "bn": "১৩টি ফল ও সবজির ফসল-পরবর্তী ক্ষতি, বাংলাদেশ কৃষি বিশ্ববিদ্যালয়ের গবেষণা",
        "en": "Post-harvest loss of 13 fruits and vegetables, Bangladesh Agricultural University study",
    },
    "stat_bau_source": {"bn": "উৎস: UNB-র প্রতিবেদন, The Financial Express-এ প্রকাশিত", "en": "Source: UNB report in The Financial Express"},
    "stat_ranges_note": {
        "bn": "ক্ষতির দুটি হিসাব আলাদা গবেষণা থেকে এসেছে, তাই আলাদা দেখানো হয়েছে, একসাথে মেলানো হয়নি।",
        "en": "The two loss ranges come from different studies, so they are shown separately and never combined.",
    },
    # Home page tabs, previews built with sample data and the real engine
    "tabs_title": {"bn": "ফসলঘড়িতে যা করা যায়", "en": "What you can do with FosholGhori"},
    "tabs_intro": {
        "bn": "প্রতিটি উদাহরণ নমুনা তথ্য দিয়ে আসল হিসাব-ইঞ্জিনে তৈরি।",
        "en": "Each preview uses sample data and the real calculation engine.",
    },
    "tab_shelf": {"bn": "বাকি সময়", "en": "Shelf life"},
    "tab_plan": {"bn": "বিক্রির হিসাব", "en": "Selling plan"},
    "tab_board": {"bn": "ক্রেতাদের লট তালিকা", "en": "Buyer board"},
    "tab_advice": {"bn": "উৎসসহ পরামর্শ", "en": "Cited advice"},
    "tab_shelf_text": {
        "bn": "ফসল, জেলা আর তোলার পর কত ঘণ্টা হলো, তা দিন। আবহাওয়া মিলিয়ে ফসলঘড়ি দেখায় আর কত সময় ভালো থাকবে এবং ঝুঁকি কতটা।",
        "en": "Give the crop, the district and the hours since harvest. FosholGhori applies the weather and shows the time left and the risk.",
    },
    "tab_plan_text": {
        "bn": "এখনই বিক্রি, দূরের বাজারে নেওয়া, নাকি কিছুক্ষণ রেখে দেওয়া: প্রতিটির নিট আয় আর ঝুঁকি পাশাপাশি দেখুন।",
        "en": "Sell now, take it to a farther market, or hold it: see the net income and the risk of each side by side.",
    },
    "tab_board_text": {
        "bn": "তালিকায় দেওয়া লট ক্রেতারা বাকি সময়সহ দেখেন। কৃষক অনুরোধ গ্রহণ করলে তবেই দুজনের ফোন নম্বর দেখা যায়।",
        "en": "Buyers see listed lots with the time left. Phone numbers are shown only after the farmer accepts a request.",
    },
    "tab_advice_text": {
        "bn": "ফসল রাখা নিয়ে প্রশ্ন করুন। উত্তর আসে কেবল সূচিভুক্ত নথি থেকে, প্রতিটি উৎসের নাম আর পাতার নম্বরসহ।",
        "en": "Ask how to keep your produce. Answers come only from the indexed documents, with each source and page number.",
    },
    "tab_register_cta": {"bn": "নিবন্ধন করে ব্যবহার করুন", "en": "Register to use it"},
    "preview_plan_caption": {
        "bn": "{qty} কেজি লাল টমেটো, তোলার পর {hours} ঘণ্টা, সারাক্ষণ ২৫ ডিগ্রি সেলসিয়াস, নমুনা দাম ও খরচ।",
        "en": "{qty} kg red tomato, {hours} hours after harvest, a constant 25 C, sample prices and costs.",
    },
    "preview_plan_net": {"bn": "নিট {net} টাকা", "en": "Net Tk {net}"},
    "preview_board_note": {
        "bn": "নমুনা লট, সারাক্ষণ ২৮ ডিগ্রি সেলসিয়াস ধরে হিসাব। আসল তালিকায় প্রতিটি জেলার আবহাওয়া ব্যবহার হয়।",
        "en": "A sample lot, calculated at a constant 28 C. The real board uses each district's weather.",
    },
    "preview_advice_docs": {"bn": "উত্তর আসে {n}টি সূচিভুক্ত নথি থেকে, যেমন:", "en": "Answers come from {n} indexed documents, such as:"},
    "preview_advice_not_found": {
        "bn": "নথিতে উত্তর না থাকলে ফসলঘড়ি সরাসরি তা জানায়, অনুমান করে উত্তর বানায় না।",
        "en": "If the documents do not cover a question, FosholGhori says so instead of guessing.",
    },
    # Home page: audience cards
    "aud_title": {"bn": "কার জন্য", "en": "Who it is for"},
    "aud_farmer_title": {"bn": "কৃষকের জন্য", "en": "For farmers"},
    "aud_farmer_1": {
        "bn": "তোলা ফসল আর কত ঘণ্টা ভালো থাকবে, জেলার আবহাওয়া মিলিয়ে জানুন।",
        "en": "Know how many hours your harvest will stay good, using your district's weather.",
    },
    "aud_farmer_2": {"bn": "কোথায় আর কখন বিক্রি করলে লাভ বেশি, ঝুঁকিসহ তুলনা করুন।", "en": "Compare where and when to sell, with the risk of each option."},
    "aud_farmer_3": {"bn": "লট তালিকায় দিন, কোন ক্রেতার অনুরোধ নেবেন তা নিজে ঠিক করুন।", "en": "List a lot and choose which buyer request to accept."},
    "aud_buyer_title": {"bn": "ক্রেতার জন্য", "en": "For buyers"},
    "aud_buyer_1": {"bn": "কোন লট আগে নষ্ট হতে পারে, বাকি সময় দেখে বুঝুন।", "en": "See from the time left which lots need to move first."},
    "aud_buyer_2": {"bn": "ফসল আর জেলা দিয়ে লট খুঁজুন।", "en": "Filter lots by crop and district."},
    "aud_buyer_3": {"bn": "পরিমাণ আর দাম জানিয়ে অনুরোধ পাঠান।", "en": "Send a request with the quantity and your price."},
    # Home page: evidence band
    "evidence_title": {"bn": "প্রতিটি সংখ্যার পেছনে উৎস", "en": "A source behind every number"},
    "evidence_intro": {
        "bn": "সংরক্ষণের মান, ক্ষতির হার আর পরামর্শের নথি, সবই প্রকাশিত উৎস থেকে। নিচে প্রতিটির লিংক আছে।",
        "en": "Storage values, loss figures and advice documents all come from published sources, linked below.",
    },
    "evidence_names_label": {"bn": "উৎসের প্রতিষ্ঠান", "en": "Source organisations"},
    "evidence_figures": {"bn": "সংখ্যা ও মানের উৎস", "en": "Sources of figures and values"},
    "evidence_bau": {
        "bn": "বাংলাদেশ কৃষি বিশ্ববিদ্যালয়ের ফসল-পরবর্তী ক্ষতির গবেষণা (হাসান, চৌধুরী ও আখতার), UNB-র প্রতিবেদন প্রকাশিত:",
        "en": "Bangladesh Agricultural University post-harvest loss study (Hassan, Chowdhury and Akhter), reported by UNB in",
    },
    "evidence_docs": {"bn": "উৎসসহ পরামর্শের নথি", "en": "Documents behind the cited advice"},
    # Home page: FAQ
    "faq_title": {"bn": "সাধারণ প্রশ্ন", "en": "Questions"},
    "faq_q1": {"bn": "ফসলঘড়ি কি বিনামূল্যে?", "en": "Is FosholGhori free?"},
    "faq_a1": {
        "bn": "হ্যাঁ। এটি একটি অবাণিজ্যিক প্রতিযোগিতা প্রকল্প, ব্যবহারে কোনো টাকা লাগে না।",
        "en": "Yes. It is a non commercial competition project and costs nothing to use.",
    },
    "faq_q2": {"bn": "বাকি সময়ের হিসাব কতটা ঠিক?", "en": "How accurate is the time left?"},
    "faq_a2": {
        "bn": "এটি FAO-র প্রকাশিত সংরক্ষণ মান আর আবহাওয়ার পূর্বাভাস থেকে করা অনুমান, তাই একটি সীমা দেখানো হয়। এটি নিশ্চয়তা নয়, ফসল নিজে দেখে মিলিয়ে নিন।",
        "en": "It is an estimate from FAO's published storage values and the weather forecast, so it is shown as a range. It is not a guarantee; check the produce yourself.",
    },
    "faq_q3": {"bn": "আবহাওয়ার তথ্য কোথা থেকে আসে?", "en": "Where does the weather come from?"},
    "faq_a3": {
        "bn": "Open-Meteo থেকে প্রতিটি জেলার প্রতি ঘণ্টার তাপমাত্রা আসে। তা না পাওয়া গেলে মৌসুমের গড় তাপমাত্রা ব্যবহার হয়, আর পাতায় তা লেখা থাকে।",
        "en": "Hourly temperatures for each district come from Open-Meteo. If they are not available, seasonal averages are used and the page says so.",
    },
    "faq_q4": {"bn": "আমার ফোন নম্বর কে দেখতে পায়?", "en": "Who can see my phone number?"},
    "faq_a4": {
        "bn": "কৃষক একটি অনুরোধ গ্রহণ না করা পর্যন্ত কেউ না। তখন কেবল সেই কৃষক আর ক্রেতা একে অপরের নম্বর দেখেন।",
        "en": "No one, until a farmer accepts a request. Then only that farmer and that buyer see each other's number.",
    },
    "faq_q5": {"bn": "প্রশ্নের উত্তর নথিতে না থাকলে কী হয়?", "en": "What if the documents do not answer my question?"},
    "faq_a5": {
        "bn": "ফসলঘড়ি তা সরাসরি জানায় আর স্থানীয় কৃষি সম্প্রসারণ কর্মকর্তার কাছে জিজ্ঞেস করতে বলে। উত্তর বানিয়ে দেয় না।",
        "en": "FosholGhori says so and suggests asking your local agriculture extension officer. It does not make up an answer.",
    },
    # Home page: closing call to action and photos
    "cta_title": {"bn": "আজ তোলা ফসলের হিসাব এখনই দেখুন", "en": "Check today's harvest now"},
    "cta_text": {
        "bn": "দ্রুত হিসাবের জন্য লগইন লাগে না। লট তালিকায় দিতে বা পরামর্শ পেতে নিবন্ধন করুন।",
        "en": "The quick check needs no login. Register to list lots or to ask for advice.",
    },
    "footer_photos": {"bn": "ছবি", "en": "Photos"},
    "footer_photo_via": {"bn": "উইকিমিডিয়া কমন্স থেকে", "en": "via Wikimedia Commons"},
    "photo_tomatoes": {"bn": "স্তূপ করা লাল টমেটো", "en": "A pile of red tomatoes"},
    "photo_paddy": {"bn": "গ্রামের সবুজ ধানক্ষেতের মাঝ দিয়ে সরু মেঠোপথ", "en": "A narrow path through green paddy fields in a village"},
    "photo_kanaighat": {
        "bn": "ওপর থেকে দেখা কানাইঘাটের নদীতীরের সবজির হাট, ঝুড়িভর্তি টমেটো, বেগুন আর নৌকা",
        "en": "Kanaighat riverside vegetable market seen from above, with baskets of tomato and brinjal and boats",
    },
    "photo_brinjal": {"bn": "ঢাকার বাজারে বিক্রির জন্য সাজানো বেগুন", "en": "Brinjal on sale at a Dhaka market"},
    "photo_gourd": {"bn": "ঢাকার বাজারে দড়িতে বাঁধা লাউ আর শাক", "en": "Bottle gourds tied with string and leafy greens at a Dhaka market"},
    "photo_harvest_boat": {
        "bn": "সুরমা নদীতে ফুলকপি আর বাঁধাকপি বোঝাই নৌকা, ওপর থেকে দেখা",
        "en": "A boat loaded with cauliflower and cabbage on the Surma river, seen from above",
    },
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
    "quick_remaining_single": {
        "bn": "আরও প্রায় {n} ঘণ্টা ভালো থাকতে পারে (প্রায় {days} দিন)।",
        "en": "It may stay good for about {n} more hours (about {days} days).",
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
        "bn": "তাপমাত্রা বাড়লে ফসল দ্রুত নষ্ট হয়। এই হার FAO বুলেটিন ১৫২, টেবিল ১ থেকে নেওয়া। টেবিলটি ঠান্ডায় ক্ষতি হয় না এমন ফসলের জন্য, তাই এখানে এটি আনুমানিক।",
        "en": "Produce spoils faster when it is warmer. The rate comes from FAO Bulletin 152, Table 1. That table is for produce that is not chilling sensitive, so here it is an approximation.",
    },
    "method_crop": {
        "bn": "এই ফসল {ref_low} থেকে {ref_high} ডিগ্রিতে {life_low} থেকে {life_high} দিন ভালো থাকে (FAO বুলেটিন ১৫১, টেবিল ৫)। কম সংখ্যাটি কম আয়ু ধরে, বেশি সংখ্যাটি বেশি আয়ু ধরে।",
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
    "source_fao_151": {"bn": "FAO বুলেটিন ১৫১, টেবিল ৫ (সংরক্ষণ তাপমাত্রা ও আয়ু)", "en": "FAO Bulletin 151, Table 5 (storage temperature and life)"},
    "source_fao_152": {"bn": "FAO বুলেটিন ১৫২, টেবিল ১ ও ২ (পচনের হার, নিরাপদ তাপমাত্রা)", "en": "FAO Bulletin 152, Tables 1 and 2 (spoilage rate, safe temperature)"},
    "div_Barishal": {"bn": "বরিশাল", "en": "Barishal"},
    "div_Chattogram": {"bn": "চট্টগ্রাম", "en": "Chattogram"},
    "div_Dhaka": {"bn": "ঢাকা", "en": "Dhaka"},
    "div_Khulna": {"bn": "খুলনা", "en": "Khulna"},
    "div_Mymensingh": {"bn": "ময়মনসিংহ", "en": "Mymensingh"},
    "div_Rajshahi": {"bn": "রাজশাহী", "en": "Rajshahi"},
    "div_Rangpur": {"bn": "রংপুর", "en": "Rangpur"},
    "div_Sylhet": {"bn": "সিলেট", "en": "Sylhet"},
    # Lots
    "nav_lots": {"bn": "আমার লট", "en": "My lots"},
    "lots_title": {"bn": "আমার লট", "en": "My lots"},
    "lots_subtitle": {"bn": "যে লট সবচেয়ে আগে নষ্ট হতে পারে, সেটি সবার উপরে।", "en": "The lot that may spoil first is at the top."},
    "lots_new": {"bn": "নতুন লট", "en": "New lot"},
    "lots_empty_title": {"bn": "এখনো কোনো লট নেই", "en": "No lots yet"},
    "lots_empty_text": {"bn": "তোলা ফসলের একটি লট যোগ করুন। বাকি সময় আর বিক্রির হিসাব এখানে দেখা যাবে।", "en": "Add a lot of harvested produce. Its time left and selling plan will show here."},
    "lots_closed_title": {"bn": "বন্ধ করা লট", "en": "Closed lots"},
    "lot_summary": {"bn": "{qty} কেজি, {district}", "en": "{qty} kg, {district}"},
    "lot_harvested_ago": {"bn": "তোলার পর {n} ঘণ্টা", "en": "{n} hours since harvest"},
    "lot_open": {"bn": "লট দেখুন", "en": "Open lot"},
    "lot_create_title": {"bn": "নতুন লট", "en": "New lot"},
    "lot_create_intro": {"bn": "তোলা ফসলের তথ্য দিন। পরে বদলাতে পারবেন।", "en": "Enter the harvested produce. You can change it later."},
    "lot_edit_title": {"bn": "লট বদলান", "en": "Edit lot"},
    "lot_save": {"bn": "লট সংরক্ষণ করুন", "en": "Save lot"},
    "lot_edit": {"bn": "বদলান", "en": "Edit"},
    "lot_close": {"bn": "লট বন্ধ করুন", "en": "Close lot"},
    "lot_close_help": {"bn": "বিক্রি শেষ হলে বা আর দরকার না থাকলে লটটি বন্ধ করুন।", "en": "Close the lot when it is sold or no longer needed."},
    "lot_detail_title": {"bn": "{crop}, {qty} কেজি", "en": "{crop}, {qty} kg"},
    "lot_detail_subtitle": {"bn": "{district} জেলা। তোলার পর {age} ঘণ্টা।", "en": "{district} district. {age} hours since harvest."},
    "lot_shelf_title": {"bn": "আর কত সময় ভালো থাকবে", "en": "Time left"},
    "lot_status": {"bn": "অবস্থা", "en": "Status"},
    "status_draft": {"bn": "খসড়া", "en": "Draft"},
    "status_listed": {"bn": "তালিকায়", "en": "Listed"},
    "status_reserved": {"bn": "সংরক্ষিত", "en": "Reserved"},
    "status_closed": {"bn": "বন্ধ", "en": "Closed"},
    "msg_lot_saved": {"bn": "লট সংরক্ষণ হয়েছে।", "en": "Lot saved."},
    "msg_lot_closed": {"bn": "লট বন্ধ করা হয়েছে।", "en": "Lot closed."},
    "msg_lot_is_closed": {"bn": "বন্ধ করা লট বদলানো যায় না।", "en": "A closed lot cannot be changed."},
    "msg_farmers_only": {"bn": "এই পাতা শুধু কৃষকদের জন্য।", "en": "This page is for farmers only."},
    "field_harvested_at": {"bn": "কখন তোলা হয়েছে", "en": "Harvest time"},
    "help_harvested_at": {"bn": "গত {max} ঘণ্টার মধ্যে, ভবিষ্যতের সময় নয়।", "en": "Within the last {max} hours, not in the future."},
    "err_harvest_future": {"bn": "তোলার সময় ভবিষ্যতে হতে পারে না।", "en": "The harvest time cannot be in the future."},
    "err_harvest_old": {"bn": "গত {max} ঘণ্টার মধ্যে তোলা ফসলের হিসাবই করা যায়।", "en": "Only produce harvested within the last {max} hours can be estimated."},
    "help_quantity": {"bn": "০ এর বেশি, {max} কেজি পর্যন্ত।", "en": "More than 0, up to {max} kg."},
    "err_quantity": {"bn": "০ এর বেশি এবং {max} কেজি পর্যন্ত একটি সংখ্যা দিন।", "en": "Enter a number above 0 and up to {max} kg."},
    "err_number": {"bn": "একটি সংখ্যা দিন।", "en": "Enter a number."},
    "choose_crop": {"bn": "ফসল বেছে নিন", "en": "Choose a crop"},
    # Rescue plan
    "plan_title": {"bn": "বিক্রির হিসাব", "en": "Selling plan"},
    "plan_intro": {
        "bn": "এখনই বিক্রি, দূরের বাজার আর রেখে পরে বিক্রি, তিনটি মিলিয়ে দেখুন। দাম ও খরচ টাকায় দিন।",
        "en": "Compare selling now, a farther market and holding to sell later. Enter prices and costs in taka.",
    },
    "plan_sample_note": {
        "bn": "ঘরে নমুনা মান বসানো আছে। নিজের দাম আর খরচ দিয়ে বদলে নিন।",
        "en": "The fields hold sample values. Replace them with your own prices and costs.",
    },
    "plan_submit": {"bn": "হিসাব করুন", "en": "Calculate"},
    "working": {"bn": "হিসাব হচ্ছে, একটু অপেক্ষা করুন।", "en": "Calculating, please wait."},
    "working_board": {"bn": "লট খোঁজা হচ্ছে, একটু অপেক্ষা করুন।", "en": "Finding lots, please wait."},
    "err_network": {
        "bn": "সার্ভারে পৌঁছানো যায়নি। ইন্টারনেট সংযোগ দেখে আবার চেষ্টা করুন। বিনামূল্যের সার্ভার ঘুম থেকে জাগলে এক মিনিট লাগতে পারে।",
        "en": "Could not reach the server. Check your connection and try again. The free server can take a minute to wake up.",
    },
    "err404_title": {"bn": "পাতাটি পাওয়া যায়নি", "en": "Page not found"},
    "err404_text": {"bn": "ঠিকানাটি ভুল, অথবা পাতাটি আপনার জন্য নয়। হোম থেকে আবার শুরু করুন।", "en": "The address is wrong, or the page is not yours. Start again from the home page."},
    "err403_title": {"bn": "এই পাতা আপনার জন্য নয়", "en": "This page is not for you"},
    "err403_text": {"bn": "এই কাজের অনুমতি আপনার নেই।", "en": "You do not have permission to do this."},
    "board_count": {"bn": "পাওয়া লট: {n}", "en": "Lots found: {n}"},
    "plan_table_caption": {"bn": "বিকল্পগুলোর তুলনা", "en": "Options compared"},
    "plan_table_caption_sample": {"bn": "বিকল্পগুলোর তুলনা (নমুনা মান)", "en": "Options compared (sample values)"},
    "option_now": {"bn": "এখনই বিক্রি (কাছের বাজার)", "en": "Sell now (nearby market)"},
    "option_market": {"bn": "দূরের বাজারে বিক্রি", "en": "Sell at a farther market"},
    "option_hold": {"bn": "রেখে পরে বিক্রি", "en": "Hold and sell later"},
    "option_optional": {"bn": "ঐচ্ছিক। দাম খালি রাখলে এই বিকল্প বাদ যাবে।", "en": "Optional. Leave the price empty to skip this option."},
    "field_price_per_kg": {"bn": "দাম (টাকা প্রতি কেজি)", "en": "Price (taka per kg)"},
    "field_transport_cost": {"bn": "পরিবহন খরচ (টাকা)", "en": "Transport cost (taka)"},
    "field_other_cost": {"bn": "অন্যান্য খরচ (টাকা)", "en": "Other cost (taka)"},
    "field_travel_hours": {"bn": "যেতে কত ঘণ্টা", "en": "Travel hours"},
    "field_hold_hours": {"bn": "কত ঘণ্টা রাখবেন", "en": "Hours to hold"},
    "field_condition": {"bn": "এই সময়ে কোথায় থাকবে", "en": "Kept where during this time"},
    "err_price": {"bn": "{min} থেকে {max} টাকার মধ্যে দাম দিন।", "en": "Enter a price from {min} to {max} taka."},
    "err_cost": {"bn": "০ থেকে {max} টাকার মধ্যে দিন।", "en": "Enter an amount from 0 to {max} taka."},
    "err_option_hours": {"bn": "০ থেকে {max} ঘণ্টার মধ্যে দিন।", "en": "Enter hours from 0 to {max}."},
    "col_option": {"bn": "বিকল্প", "en": "Option"},
    "col_net_taka": {"bn": "নিট আয় (টাকা)", "en": "Net (taka)"},
    "col_time_used": {"bn": "আয়ু খরচ", "en": "Life used"},
    "col_remaining_after": {"bn": "পরে বাকি থাকবে", "en": "Left afterwards"},
    "col_risk": {"bn": "ঝুঁকি", "en": "Risk"},
    "col_break_even": {"bn": "সমান-লাভের সীমা", "en": "Break even loss"},
    "pct_range": {"bn": "{low}% থেকে {high}%", "en": "{low}% to {high}%"},
    "pct_single": {"bn": "প্রায় {n}%", "en": "About {n}%"},
    "hours_range": {"bn": "{low} থেকে {high} ঘণ্টা", "en": "{low} to {high} hours"},
    "hours_about": {"bn": "প্রায় {n} ঘণ্টা", "en": "About {n} hours"},
    "break_even_value": {"bn": "{pct}% পর্যন্ত নষ্ট হলেও এখনকার চেয়ে বেশি", "en": "Beats selling now unless over {pct}% is lost"},
    "break_even_never": {"bn": "এখন বিক্রির চেয়ে কখনো বেশি নয়", "en": "Never beats selling now"},
    "break_even_na": {"bn": "প্রযোজ্য নয়", "en": "Not applicable"},
    "recommended": {"bn": "সুপারিশ", "en": "Recommended"},
    "rec_normal": {
        "bn": "সুপারিশ: {option}। ঝুঁকিপূর্ণ নয় এমন বিকল্পগুলোর মধ্যে এতে নিট আয় সবচেয়ে বেশি, {net} টাকা।",
        "en": "Recommended: {option}. It has the highest net, {net} taka, among the options that are not Unsafe.",
    },
    "rec_all_unsafe": {
        "bn": "সব বিকল্পই ঝুঁকিপূর্ণ। যত দ্রুত সম্ভব বিক্রি করুন, কারণ পরে বিক্রি করতে গেলে ফসল নষ্ট হয়ে যেতে পারে।",
        "en": "Every option is Unsafe. Sell as soon as possible, because the produce may spoil before a later sale.",
    },
    "plan_method": {
        "bn": "নিট আয় = দাম x পরিমাণ, তা থেকে পরিবহন ও অন্যান্য খরচ বাদ। আয়ু খরচ ও ঝুঁকি ইঞ্জিনের হিসাব, কম আয়ু ধরে। সমান-লাভের সীমা হলো কতটা ফসল নষ্ট হলে এই বিকল্প আর এখন বিক্রির চেয়ে লাভজনক থাকে না।",
        "en": "Net = price x quantity, minus transport and other costs. Life used and risk come from the engine, using the shorter life. Break even loss is how much of the produce can be lost before this option stops beating selling now.",
    },
    # Advice
    "advice_title": {"bn": "ফসল রাখা নিয়ে প্রশ্ন করুন", "en": "Ask about handling"},
    "advice_intro": {
        "bn": "উত্তর আসে শুধু আমাদের উৎস নথি থেকে, উৎসের নামসহ। বাংলায় প্রশ্ন করলে বাংলায় উত্তর পাবেন।",
        "en": "Answers come only from our source documents, with the sources named. Ask in English for an English answer.",
    },
    "field_question": {"bn": "আপনার প্রশ্ন", "en": "Your question"},
    "help_question": {"bn": "যেমন: ফসল তোলার পর সন্ধ্যা পর্যন্ত টমেটো কীভাবে ভালো রাখব?", "en": "For example: how do I keep the tomatoes good until evening after harvest?"},
    "err_question": {"bn": "৫০০ অক্ষরের মধ্যে একটি প্রশ্ন লিখুন।", "en": "Write a question of up to 500 characters."},
    "advice_submit": {"bn": "উত্তর খুঁজুন", "en": "Find the answer"},
    "advice_waking": {
        "bn": "উত্তর খোঁজা হচ্ছে। বিনামূল্যের সার্ভার বা মডেল ঘুম থেকে জাগলে এক মিনিট পর্যন্ত লাগতে পারে।",
        "en": "Looking for the answer. If the free server or model is waking up, this can take up to a minute.",
    },
    "advice_answer_title": {"bn": "উত্তর", "en": "Answer"},
    "advice_sources": {"bn": "উৎস থেকে নেওয়া অংশ", "en": "From the sources"},
    "advice_page": {"bn": "পৃষ্ঠা {page}", "en": "page {page}"},
    "advice_open_source": {"bn": "মূল নথি খুলুন", "en": "Open the original"},
    "advice_provider": {"bn": "উত্তর লিখেছে:", "en": "Written by:"},
    "provider_groq": {"bn": "Groq", "en": "Groq"},
    "provider_space": {"bn": "হাগিং ফেস-এ ফসলঘড়ির মডেল (Qwen3.5)", "en": "FosholGhori model on Hugging Face (Qwen3.5)"},
    "advice_cached": {"bn": "আগের একই প্রশ্নের উত্তর থেকে।", "en": "From an earlier answer to the same question."},
    "advice_translated": {
        "bn": "ইংরেজি নথিতে খোঁজার জন্য প্রশ্নটি ইংরেজিতে অনুবাদ করা হয়েছে।",
        "en": "Your question was translated to search the English documents.",
    },
    "advice_not_found_title": {"bn": "উৎসে পাওয়া যায়নি", "en": "Not found in the sources"},
    "advice_not_found": {
        "bn": "এই প্রশ্নের উত্তর আমাদের উৎস নথিতে নেই। স্থানীয় কৃষি সম্প্রসারণ কর্মকর্তার কাছে জিজ্ঞেস করুন।",
        "en": "Our source documents do not cover this question. Please ask your local agriculture extension officer.",
    },
    "advice_retrieval_only_title": {"bn": "শুধু উৎসের অংশ", "en": "Retrieval only"},
    "advice_retrieval_only": {
        "bn": "এখন উত্তর লেখা গেল না। নিচে উৎস থেকে সবচেয়ে কাছের অংশগুলো দেওয়া হলো, নিজে পড়ে দেখুন।",
        "en": "An answer could not be written right now. These are the closest passages from the sources; please read them yourself.",
    },
    "advice_lexical_title": {"bn": "অর্থভিত্তিক খোঁজ বন্ধ", "en": "Meaning based search is off"},
    "advice_lexical": {
        "bn": "এখন শব্দ মিলিয়ে খোঁজা হয়েছে, তাই ফল কম নির্ভুল হতে পারে।",
        "en": "A keyword search was used instead, so the results may be less accurate.",
    },
    "advice_rate_limited": {
        "bn": "এক ঘণ্টায় {limit}টির বেশি প্রশ্ন করা যায় না। কিছুক্ষণ পরে আবার চেষ্টা করুন।",
        "en": "You can ask up to {limit} questions an hour. Please try again later.",
    },
    # Publish and marketplace
    "lot_publish": {"bn": "ক্রেতাদের জন্য তালিকায় দিন", "en": "List for buyers"},
    "lot_publish_help": {
        "bn": "তালিকায় দিলে ক্রেতারা এই লট দেখতে ও অনুরোধ পাঠাতে পারবেন। আপনার ফোন নম্বর দেখাবে শুধু অনুরোধ গ্রহণের পরে।",
        "en": "Listed lots are visible to buyers, who can send requests. Your phone number is shown only after you accept one.",
    },
    "lot_listed_note": {"bn": "এই লট ক্রেতাদের তালিকায় আছে।", "en": "This lot is listed for buyers."},
    "lot_reserved_note": {"bn": "একটি অনুরোধ গ্রহণ করা হয়েছে। লটটি সংরক্ষিত, তালিকায় আর নেই।", "en": "A request was accepted. The lot is reserved and no longer listed."},
    "msg_lot_published": {"bn": "লট ক্রেতাদের তালিকায় দেওয়া হয়েছে।", "en": "The lot is now listed for buyers."},
    "msg_publish_draft_only": {"bn": "শুধু খসড়া লট তালিকায় দেওয়া যায়।", "en": "Only a draft lot can be listed."},
    "msg_lot_expired": {
        "bn": "হিসাব অনুযায়ী এই লটের ভালো থাকার সময় শেষ, তাই এটি তালিকায় দেওয়া বা কেনা যাবে না।",
        "en": "By the estimate this lot has reached the end of its life, so it cannot be listed or requested.",
    },
    "msg_buyers_only": {"bn": "এই পাতা শুধু ক্রেতাদের জন্য।", "en": "This page is for buyers only."},
    "nav_board": {"bn": "লট খুঁজুন", "en": "Find lots"},
    "nav_my_requests": {"bn": "আমার অনুরোধ", "en": "My requests"},
    "board_title": {"bn": "বিক্রির জন্য লট", "en": "Lots for sale"},
    "board_subtitle": {
        "bn": "যে লট সবচেয়ে আগে নষ্ট হতে পারে, সেটি সবার উপরে। সময় শেষ হয়ে যাওয়া লট দেখানো হয় না।",
        "en": "The lot that may spoil first is at the top. Lots past their estimated life are hidden.",
    },
    "board_filter": {"bn": "লট দেখান", "en": "Show lots"},
    "board_all_districts": {"bn": "সব জেলা", "en": "All districts"},
    "board_all_crops": {"bn": "সব ফসল", "en": "All crops"},
    "board_empty_title": {"bn": "এখন কোনো লট নেই", "en": "No lots right now"},
    "board_empty_text": {"bn": "অন্য জেলা বা ফসল বেছে দেখুন, অথবা পরে আবার আসুন।", "en": "Try another district or crop, or come back later."},
    "board_request": {"bn": "অনুরোধ পাঠান", "en": "Send a request"},
    "board_requested": {"bn": "অনুরোধ পাঠানো হয়েছে", "en": "Request sent"},
    "board_farmer_in": {"bn": "{district} জেলার কৃষক", "en": "Farmer in {district} district"},
    "request_title": {"bn": "অনুরোধ পাঠান", "en": "Send a request"},
    "request_intro": {
        "bn": "কতটুকু নেবেন আর কেজি প্রতি কত দেবেন, তা লিখুন। কৃষক গ্রহণ করলে দুজনেই একে অপরের ফোন নম্বর দেখবেন।",
        "en": "Say how much you want and your price per kg. If the farmer accepts, you both see each other's phone number.",
    },
    "field_offered_price": {"bn": "দাম (টাকা প্রতি কেজি)", "en": "Your price (taka per kg)"},
    "field_message": {"bn": "বার্তা (ঐচ্ছিক)", "en": "Message (optional)"},
    "help_message": {"bn": "যেমন: কখন নিতে আসবেন। ফোন নম্বর লিখবেন না।", "en": "For example when you will collect. Do not write phone numbers."},
    "help_request_quantity": {"bn": "এই লটে আছে {max} কেজি।", "en": "This lot has {max} kg."},
    "err_request_quantity": {"bn": "০ এর বেশি এবং {max} কেজি পর্যন্ত দিন।", "en": "Enter more than 0 and up to {max} kg."},
    "err_message": {"bn": "৩০০ অক্ষরের মধ্যে লিখুন।", "en": "Write up to 300 characters."},
    "err_request_pending": {"bn": "এই লটে আপনার একটি অনুরোধ এখনো অপেক্ষায় আছে।", "en": "You already have a pending request for this lot."},
    "request_submit": {"bn": "অনুরোধ পাঠান", "en": "Send request"},
    "msg_request_sent": {"bn": "অনুরোধ পাঠানো হয়েছে। কৃষকের উত্তরের অপেক্ষা করুন।", "en": "Request sent. Wait for the farmer to reply."},
    "my_requests_title": {"bn": "আমার অনুরোধ", "en": "My requests"},
    "my_requests_empty_title": {"bn": "এখনো কোনো অনুরোধ নেই", "en": "No requests yet"},
    "my_requests_empty_text": {"bn": "লট খুঁজে একটি অনুরোধ পাঠান।", "en": "Find a lot and send a request."},
    "request_status_pending": {"bn": "অপেক্ষায়", "en": "Pending"},
    "request_status_accepted": {"bn": "গ্রহণ করা হয়েছে", "en": "Accepted"},
    "request_status_declined": {"bn": "ফিরিয়ে দেওয়া হয়েছে", "en": "Declined"},
    "request_summary": {"bn": "{qty} কেজি, কেজি প্রতি {price} টাকা", "en": "{qty} kg at {price} taka per kg"},
    "request_from": {"bn": "ক্রেতা: {name}", "en": "Buyer: {name}"},
    "contact_farmer": {"bn": "কৃষকের ফোন", "en": "Farmer's phone"},
    "contact_buyer": {"bn": "ক্রেতার ফোন", "en": "Buyer's phone"},
    "contact_hidden": {"bn": "ফোন নম্বর দেখাবে অনুরোধ গ্রহণের পরে।", "en": "The phone number is shown after acceptance."},
    "requests_title": {"bn": "ক্রেতাদের অনুরোধ", "en": "Buyer requests"},
    "requests_empty": {"bn": "এখনো কোনো অনুরোধ আসেনি।", "en": "No requests yet."},
    "request_accept": {"bn": "গ্রহণ করুন", "en": "Accept"},
    "request_decline": {"bn": "ফিরিয়ে দিন", "en": "Decline"},
    "msg_request_accepted": {"bn": "অনুরোধ গ্রহণ করা হয়েছে। লটটি এখন সংরক্ষিত।", "en": "Request accepted. The lot is now reserved."},
    "msg_request_declined": {"bn": "অনুরোধ ফিরিয়ে দেওয়া হয়েছে।", "en": "Request declined."},
    "msg_request_not_pending": {"bn": "এই অনুরোধের সিদ্ধান্ত আগেই নেওয়া হয়েছে।", "en": "This request was already decided."},
    # Demo
    "demo_title": {"bn": "এক ক্লিকে দেখে নিন", "en": "Try it in one click"},
    "demo_intro": {"bn": "নমুনা অ্যাকাউন্ট দিয়ে লগইন করুন। এতে নমুনা লট আছে।", "en": "Log in with a sample account. It has sample lots."},
    "demo_farmer": {"bn": "নমুনা কৃষক হিসেবে ঢুকুন", "en": "Log in as sample farmer"},
    "demo_buyer": {"bn": "নমুনা ক্রেতা হিসেবে ঢুকুন", "en": "Log in as sample buyer"},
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
    "help_phone": {"bn": "১১ অঙ্ক, যেমন ০১৭১২৩৪৫৬৭৮", "en": "11 digits, for example 01712345678"},
    "err_phone": {
        "bn": "১১ অঙ্কের বাংলাদেশি মোবাইল নম্বর দিন, যেমন ০১৭১২৩৪৫৬৭৮।",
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
    "countdown_about": {"bn": "প্রায় {n} ঘণ্টা বাকি", "en": "About {n} hours left"},
    "gauge_sr_single": {
        "bn": "তোলার পর {elapsed} ঘণ্টা পার হয়েছে। আরও প্রায় {n} ঘণ্টা ভালো থাকতে পারে। ঝুঁকি: {risk}।",
        "en": "{elapsed} hours have passed since harvest. It may stay good for about {n} more hours. Risk: {risk}.",
    },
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
    "sg_home": {"bn": "হোম পাতার উপাদান", "en": "Home page parts"},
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


ASCII_DIGITS = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")


def from_lang_digits(value: object) -> object:
    """Turn Bangla digits typed into a form into ASCII digits. Non text values pass through."""
    return value.translate(ASCII_DIGITS) if isinstance(value, str) else value


def translate(key: str, lang: str, **params: object) -> str:
    """Look up a string and fill its placeholders, localizing digits in the values."""
    text = STRINGS[key][lang]
    if params:
        text = text.format(**{name: to_lang_digits(value, lang) for name, value in params.items()})
    return text
