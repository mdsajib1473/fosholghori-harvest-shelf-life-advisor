# FosholGhori (ফসলঘড়ি, "crop clock")

A bilingual web app (Bangla by default, English toggle) for Bangladeshi smallholders who hold freshly harvested perishable produce. For one harvested lot it estimates how much shelf life is left under the local weather, compares selling options in taka with spoilage risk, answers handling questions from cited documents only, and shows urgent lots to buyers.

Built for the TechArenaX Vibe Coding Challenge Season 01, Theme 03 Power Everyday Business, Category 2 Agriculture and Local Supply Chains. Solo entry.

Live site: [LIVE_URL_PLACEHOLDER](https://fosholghori.onrender.com)
Model service (Hugging Face Space): SPACE_URL_PLACEHOLDER
Demo video: VIDEO_URL_PLACEHOLDER
Repository: https://github.com/mdsajib1473/fosholghori-harvest-shelf-life-advisor

## The problem

A farmer who has just harvested tomatoes has to decide quickly: sell at the local market now, carry the produce to a better paying market further away, or hold it for a later sale. Each choice uses up shelf life, and heat uses it faster. Published estimates of post harvest loss of fruit and vegetables in Bangladesh differ by study, so they are quoted separately here and never merged:

- Roughly 17 to 32 percent: FAO figures reported by The Business Standard (https://www.tbsnews.net/bangladesh/bangladesh-wastes-34-food-annually-experts-1249056).
- 23.6 to 43.5 percent for 13 fruits and vegetables: Hassan, M. K., Chowdhury, B. L. D. and Akhter, N., Bangladesh Agricultural University, "Post-Harvest Loss Assessment: A Study to Formulate Policy for Loss Reduction of Fruits and Vegetables and Socio-economic Uplift of the Stakeholders", as reported by UNB in The Financial Express (8 October 2011, https://today.thefinancialexpress.com.bd/print/post-harvest-wastage-costs-country-tk-3442b-a-year) and The Daily Star (https://online91.thedailystar.net/news-detail-205621). This is a news report of the study, not the study itself, and it is kept separate from the 17 to 32 percent FAO figure.

FosholGhori turns the weather forecast and published FAO storage values into a time left estimate, puts a taka value on each selling option, and connects urgent lots with buyers.

## Who it is for

- Farmers with a harvested lot of tomato (mature green or red), brinjal, cauliflower, cabbage, banana or papaya.
- Buyers (traders, wholesalers) looking for produce that has to move soon.
- The owner, who runs the Django admin.

## Working features

Everything in this list was checked by the automated tests and in a browser walkthrough at 360 px and 1280 px wide.

1. Registration and login for farmers and buyers, with role based access. A buyer cannot open farmer pages (403), and another farmer's lot or request returns 404.
2. Public quick check (no login): crop, hours since harvest, district and storage condition give a low and high estimate of remaining time, a risk band (Safe, Tight, Unsafe as text, icon and colour) and a shelf life gauge with a text equivalent.
3. Lots: a farmer adds a lot (crop, maturity, quantity in kg, harvest time, district, storage condition). The estimate uses the Open-Meteo hourly forecast and recent past hours, and says which weather it used. If Open-Meteo fails, a seasonal temperature table is used and labelled as the fallback.
4. Rescue plan: up to three options (sell now, a farther market, hold) with net taka, time used, risk band, break even loss and a recommendation. Every number comes from the engine, never from a language model.
5. Cited advice: a handling question in Bangla or English is answered only from the indexed documents, with the cited snippet (at most 300 characters), document title, page and link. If nothing in the documents scores above the retrieval threshold, the app says "not found in the sources" and no model is called. A Bangla question gets a Bangla answer.
6. Buyer board: listed lots ordered by least remaining time, with district and crop filters. Expired lots are hidden. No farmer names or phone numbers are shown.
7. Requests: a buyer sends a request (quantity, price per kg, message); the farmer accepts or declines. Accepting reserves the lot, removes it from the board and declines the other pending requests. Phone numbers appear, as tap to call links, only to the two parties and only after acceptance.
8. Bangla interface with an English toggle. Bangla digits in visible text; numbers can be typed in Bangla or ASCII digits.
9. Demo accounts and one click demo login (when DEMO_MODE is on), with sample data labelled "sample" (নমুনা).
10. Owner admin themed with django-jazzmin: status badges, menu order, icons, search, sale options inline on the lot, read only advice log, chunk counts per document. Checked by tests; the admin has not yet been opened in a browser on the production database.
11. Every estimate and every advice result carries the disclaimer that it is an AI-generated estimate and advice, not a guarantee.

## Planned, not built

- Pooling small lots from several farmers into one buyer sized lot.
- Admin dashboard cards (cut for time).

Out of scope: payments, delivery tracking, chat, price negotiation, price forecasting, photo disease detection, voice input, a native app.

## How it works

```
Browser (Bangla or English, HTMX)
        |
Django on Render (free, 512 MB, one gunicorn worker)
   |-- engine (pure Python): shelf life, rescue plan
   |-- weather: Open-Meteo client, seasonal fallback
   |-- knowledge: retrieval, prompt building, citation validation
   |        |-- Provider 1: Groq chat completions
   |        |-- Provider 2: Hugging Face ZeroGPU Space (Gradio)
   |        '-- Last resort: retrieved passages only
   |-- market: buyer board and requests
   '-- Neon Postgres: relational data, pgvector chunks, cache table
```

- Shelf life engine: the relative deterioration rate table from FAO Agricultural Services Bulletin 152, Table 1, scaled from each crop's reference temperature and storage life in FAO Bulletin 151, Table 5, and summed hour by hour over the weather timeline. Storage offsets (shade 0 C, open sun +5 C, closed vehicle +8 C) and the risk band limits (Tight from 60 percent of life used, Unsafe above 90 percent) are design assumptions, labelled as such in the interface.
- Cited advice: eight post harvest PDFs were split into 614 chunks and embedded offline with intfloat/multilingual-e5-small (384 dimensions) into pgvector. A question is embedded by the Space's CPU endpoint, the top four chunks for the crop are retrieved, and the answer model gets them inside BEGIN DATA and END DATA markers. A reply that cites no supplied passage, cites an unknown one, is in the wrong language, contains chemical treatment advice or quotes a paraphrase only source at length is rejected and the next provider is tried. Bangla questions are first translated to English for retrieval.
- Provider chain: Groq (openai/gpt-oss-120b) answers first; the Space (Qwen3.5-9B on ZeroGPU) is the backup; if both fail, the retrieved passages are shown on their own. Every external call is cached in a Postgres cache table.
- The web process never loads a model.

Full details: [ARCHITECTURE.md](ARCHITECTURE.md). Project rules and the progress log: [AGENT.md](AGENT.md).

## Measured retrieval quality

From `manage.py eval_retrieval` on 8 Dec 2026, 50 questions in Bangla and English, some answerable from the documents and some not:

- The right passage in the top four: English 92 percent, Bangla 62 percent (Bangla questions translated first).
- At the chosen threshold of 0.855: English questions answered correctly 83 percent with 0 percent false answers; Bangla 50 percent with 7 percent false answers.

Bangla retrieval is weaker because the documents are mostly English.

## Setup

Requirements: Python 3.11, Node.js with npm (for the Tailwind build), and Git. The app itself needs Postgres with the pgvector extension (the project uses Neon). The test suite needs neither Postgres nor any API key.

```
git clone https://github.com/mdsajib1473/fosholghori-harvest-shelf-life-advisor.git fosholghori
cd fosholghori
python -m venv .venv
```

On Windows, `py -3.11 -m venv .venv` picks Python 3.11 when several versions are installed. Activate the virtual environment: `.venv\Scripts\activate` on Windows, `source .venv/bin/activate` on Linux or macOS. Then:

```
pip install -r requirements.txt
npm ci
npm run build:css
```

Run the tests (SQLite, API keys blanked, no network):

```
python manage.py test --settings=config.settings_test
```

To run the app locally, copy `.env.example` to `.env` and fill in at least `DATABASE_URL` and `DATABASE_URL_UNPOOLED` (a Postgres database with `CREATE EXTENSION vector` run once), then:

```
python manage.py migrate
python manage.py createcachetable
python manage.py seed_reference
python manage.py seed_demo
python manage.py runserver
```

Cited advice also needs `GROQ_API_KEY`, and `HF_TOKEN` with `HF_SPACE_ID` for the Space. Without the Space, set `EMBEDDER=local` and install `requirements-ingest.txt` (sentence-transformers and CPU torch) to embed questions on your own machine. Indexing the documents (`manage.py ingest_sources`) needs the source PDFs in `data/sources/`; they are not in the repository.

## Demo logins and DEMO_MODE

`python manage.py seed_demo` creates two demo accounts, `demo_farmer` and `demo_buyer`, with four sample lots (tomato, brinjal, banana, cauliflower) and one sample request. Their passwords are unusable, so the only way in is the one click buttons on the login page, which exist only when `DEMO_MODE=true`. With DEMO_MODE off, the demo login URL returns 404 and the buttons are not shown. A demo login also recreates the sample lots when they are more than 12 hours older than intended, so they never show as expired.

DEMO_MODE is off by default in `.env.example` and `render.yaml`. Turn it on in the Render environment for judging and off afterwards. Anyone who can open the site can use the demo accounts while it is on.

## Deploying to Render

The repository contains `render.yaml` (one free web service) and `build.sh`. Nothing below has been run on Render yet; this is the checklist for the first deploy.

1. Neon: use the production branch of the Neon project. Run `CREATE EXTENSION IF NOT EXISTS vector;` once in the Neon SQL editor. Copy the pooled connection string (host contains `-pooler`) for `DATABASE_URL` and the direct one for `DATABASE_URL_UNPOOLED`. Both need `sslmode=require`.
2. Create the service from `render.yaml` (Blueprint, region Ohio, the same AWS region as the Neon database, us-east-2) or as a Python web service with build command `bash build.sh` and start command `gunicorn config.wsgi:application --workers 1 --threads 4 --timeout 120`.
3. Environment variables:

   | Variable | Secret | Value |
   |---|---|---|
   | DJANGO_SECRET_KEY | yes | Generated by Render from render.yaml |
   | DATABASE_URL | yes | Neon pooled connection string |
   | DATABASE_URL_UNPOOLED | yes | Neon direct connection string, used only by build.sh for migrations |
   | GROQ_API_KEY | yes | Groq API key |
   | HF_TOKEN | yes | Hugging Face token of the Space owner (its ZeroGPU quota is used) |
   | DEBUG | no | false |
   | ALLOWED_HOSTS | no | Your custom domain if any. The Render hostname is added automatically |
   | CSRF_TRUSTED_ORIGINS | no | https:// plus a custom domain if any. The Render hostname is added automatically |
   | HF_SPACE_ID | no | mdsajib1473/fosholghori-harvest-shelf-life-advisor |
   | GROQ_MODEL | no | openai/gpt-oss-120b |
   | GROQ_TRANSLATE_MODEL | no | openai/gpt-oss-20b |
   | EMBEDDER | no | space (questions are embedded by the Space; the local embedder is not installed on Render) |
   | PROVIDER_ORDER | no | groq,space |
   | DEMO_MODE | no | false (true only while the demo is being judged) |
   | RATE_LIMIT_ADVICE_PER_HOUR | no | 20 |
   | RETRIEVAL_THRESHOLD | no | 0.855 |
   | PYTHON_VERSION | no | 3.11.9 |
   | HOME_MEDIA_CDN | no | Empty by default (sync: false in render.yaml), so Render serves the home photos. After the photos are pushed, set it to `https://cdn.jsdelivr.net/gh/mdsajib1473/fosholghori-harvest-shelf-life-advisor@<full 40-character commit hash>/static/img/home`, with no trailing slash. Example with a placeholder hash: `https://cdn.jsdelivr.net/gh/mdsajib1473/fosholghori-harvest-shelf-life-advisor@0123456789abcdef0123456789abcdef01234567/static/img/home`. Each photo falls back to the local copy if the CDN fails |
   | CROP_MEDIA_CDN | no | Empty by default (sync: false in render.yaml), so Render serves the crop photos. After the photos are pushed, set it to `https://cdn.jsdelivr.net/gh/mdsajib1473/fosholghori-harvest-shelf-life-advisor@<full 40-character commit hash>/static/img/crops`, with no trailing slash. Example with a placeholder hash: `https://cdn.jsdelivr.net/gh/mdsajib1473/fosholghori-harvest-shelf-life-advisor@0123456789abcdef0123456789abcdef01234567/static/img/crops`. Each photo falls back to the local copy if the CDN fails |

   Optional, not in render.yaml because the defaults suit Render: GROQ_TIMEOUT (20 s), SPACE_TIMEOUT (90 s), OPEN_METEO_TIMEOUT (8 s), SECURE_SSL_REDIRECT (on when DEBUG is off). Render itself sets RENDER_EXTERNAL_HOSTNAME.
4. What build.sh does on every deploy: `pip install -r requirements.txt`, `npm ci`, the Tailwind build, `collectstatic`, then `migrate` and `createcachetable` over `DATABASE_URL_UNPOOLED`, then `seed_reference` (districts and crops, safe to rerun). It never runs `seed_demo`. It needs `npm` in the Render build image; check the first build log for that step.
5. Production settings when DEBUG is off: the app refuses to start without DJANGO_SECRET_KEY, redirects HTTP to HTTPS behind Render's proxy (except /healthz/), sets secure session and CSRF cookies, HSTS for one year (no subdomains, no preload, because onrender.com belongs to Render), and serves its own 403, 404 and 500 pages without error details. `manage.py check --deploy` reports only the two expected warnings about HSTS subdomains and preload.
6. Create the admin account from your own PC. The local `.env` points at the same Neon production branch, so run `python manage.py createsuperuser` locally.
7. Run `python manage.py seed_demo` once by hand from your PC (same database). Do not add it to build.sh.
8. UptimeRobot: add an HTTP monitor on `https://YOUR_RENDER_HOST/healthz/` (it answers `{"status": "ok"}` without touching the database) and one on the Space URL, every 5 minutes.
9. Warm up before a demo: a free Render service sleeps after 15 idle minutes and the first request can take about a minute. Open the site, then ask one advice question so the Space's embedding endpoint is awake (a cold Space answered in 15.7 s in our test; a sleeping Space takes longer). If the Space does not answer within SPACE_TIMEOUT, the app falls back to keyword search and says so on the page.

## Sources and licences

Shelf life values:

- FAO Agricultural Services Bulletin 151, Table 5 (storage temperature and life): https://www.fao.org/4/y4893e/y4893e06.htm
- FAO Agricultural Services Bulletin 152, Tables 1 and 2 (deterioration rate, lowest safe temperature): https://www.fao.org/4/y5431e/y5431e04.htm

Documents indexed for cited advice (the PDFs are not in the repository; metadata is in `data/sources.csv`):

| Document | Year | Terms |
|---|---|---|
| Post-harvest management of tomato for quality and safety assurance (FAO) | 2018 | Copying for non-commercial use with acknowledgement of FAO |
| Post-harvest management of banana for quality and safety assurance (FAO) | 2018 | Same |
| Post-harvest management of mango for quality and safety assurance (FAO) | 2018 | Same |
| Home-based fruit and vegetable processing in Afghanistan, Book One (FAO) | 2008 | Reproduction for educational or non-commercial purposes with full acknowledgement |
| Handling of fresh fruits, vegetables and root crops: a training manual for Grenada (FAO) | not stated | Licence not stated: only short cited snippets with a link are shown, and the model must paraphrase |
| Papaya (pawpaw): post-harvest operations, INPhO compendium (FAO INPhO) | 2003 | Same |
| Postharvest processing technology for food and nutritional security (BARC) | 2025 | Same |
| Integration of postharvest technologies and best practices in the value chains of fruits and vegetables (BARI) | 2022 | Same |

Other data and assets:

- Weather data by Open-Meteo.com (https://open-meteo.com/), licensed CC BY 4.0 (https://open-meteo.com/en/licence). Free use is non-commercial. The attribution is shown with every estimate and in the footer.
- District list and coordinates: Districts of Bangladesh, Wikipedia (https://en.wikipedia.org/wiki/Districts_of_Bangladesh).
- Home page photos, all from Wikimedia Commons and used exactly as Commons serves them at 1920 px wide (credited on the page footer too):
  - "Bangladeshi Tomato" by Jubair Bin Iqbal, CC BY-SA 4.0: https://commons.wikimedia.org/wiki/File:Bangladeshi_Tomato.jpg
  - "Rural Paddy Field Path Bangladesh" by Ramim Hosain, CC BY 4.0: https://commons.wikimedia.org/wiki/File:Rural_Paddy_Field_Path_Bangladesh.jpg
  - "Kanaighat Vegetable Market" by Ayman Nakib Badhan, CC BY-SA 4.0: https://commons.wikimedia.org/wiki/File:Kanaighat_Vegetable_Market.jpg
  - "Brinjal of Bangladesh (1)" by Salim_Khandoker, CC BY-SA 3.0: https://commons.wikimedia.org/wiki/File:Brinjal_of_Bangladesh_(1).jpg
  - "Vegetables market in Dhaka" by NahidSultan, CC BY-SA 3.0: https://commons.wikimedia.org/wiki/File:Vegetables_market_in_Dhaka.jpg
  - "Winter Harvest!" by Ayman Nakib Badhan, CC BY-SA 4.0: https://commons.wikimedia.org/wiki/File:Winter_Harvest!.jpg
- Crop photos (static/img/crops/), one per crop profile, all from Wikimedia Commons and used exactly as Commons serves them at 960 px wide (credited on the page footer too):
  - Tomato, mature green: "কাঁচা টমেটো" by Rocky Masum, CC BY-SA 4.0: https://commons.wikimedia.org/wiki/File:কাঁচা_টমেটো.jpg
  - Tomato, red: "Bangladeshi Tomato" by Jubair Bin Iqbal, CC BY-SA 4.0: https://commons.wikimedia.org/wiki/File:Bangladeshi_Tomato.jpg
  - Brinjal: "Brinjal of Bangladesh (1)" by Salim_Khandoker, CC BY-SA 3.0: https://commons.wikimedia.org/wiki/File:Brinjal_of_Bangladesh_(1).jpg
  - Cabbage: "Brassica oleracea 2011 G1" by George Chernilevsky, public domain: https://commons.wikimedia.org/wiki/File:Brassica_oleracea_2011_G1.jpg
  - Cauliflower: "Cauliflower2" by Luta68, CC BY 4.0: https://commons.wikimedia.org/wiki/File:Cauliflower2.jpg
  - Banana: "সবরী কলা" by Sd Raihan, CC BY-SA 4.0: https://commons.wikimedia.org/wiki/File:সবরী_কলা.jpg
  - Papaya: "Papaya 1 Bangladesh" by Salim_Khandoker, CC BY-SA 3.0: https://commons.wikimedia.org/wiki/File:Papaya_1_Bangladesh_.jpg
- Anek Bangla font by Ek Type and Hind Siliguri font by Indian Type Foundry: SIL Open Font License 1.1, subset and self-hosted (licences in static/vendor/fonts/). Noto Sans Bengali fallback font: SIL Open Font License 1.1. Lucide icons: ISC licence. HTMX: Zero-Clause BSD. Tailwind CSS (build tool): MIT.
- Code: MIT licence, see LICENSE.

## AI tools used

- Claude Code with Anthropic Claude models: planning, writing and testing the code, under the owner's review.
- Groq, openai/gpt-oss-120b: answers advice questions in the app. openai/gpt-oss-20b: translates Bangla questions to English for retrieval.
- Qwen3.5-9B on a Hugging Face ZeroGPU Space: backup answer model.
- intfloat/multilingual-e5-small: embeddings for retrieval.

## Known limits

1. Shelf life is an approximation from a general FAO table, not a measurement. Humidity, variety, damage, disease and ethylene are not modelled.
2. Cabbage uses a cold storage life, so ambient estimates look too long (14 to 17 days at 25 C); the result carries a caution note. Brinjal has a single life value, so its range is a single number.
3. Prices and transport costs are entered by the user, or are sample values labelled "sample".
4. Bangla questions are matched against mostly English documents (see the measured figures above). The only Bangla text in the documents (19 pages of the BARC manual) has a broken font map and is skipped.
5. Groq's free tier returned HTTP 429 when ten questions were asked within a minute; the app retries once and then falls back to the Space.
6. The free Space has a few GPU minutes a day and may be asleep; the free Render service wakes slowly if the monitor misses a ping.
7. Open-Meteo free access is for non-commercial use and needs attribution.
8. The app has been run locally against the production database, but not yet on Render.

## Demo video outline

Follows the acceptance story in AGENT.md. About three minutes.

1. Open the live site in Bangla. Show the home page and the language toggle.
2. Log in as the demo farmer with one click.
3. Add 200 kg of red tomato harvested this morning in Dhaka, kept in shade. Show the time left range, the risk band, the gauge and which weather was used.
4. Open the rescue plan: the local market against a city market three hours away. Show net taka, risk, break even loss and the recommendation, and point out the "sample" labels.
5. Ask "ফসল তোলার পর সন্ধ্যা পর্যন্ত টমেটো কীভাবে ভালো রাখব?" (how do I keep tomatoes good until evening after harvest). Show the Bangla answer, the cited snippets with title, page and link, the provider and the disclaimer.
6. Ask a question the documents do not cover, "আজ ঢাকায় টমেটোর দাম কত?" (what is the tomato price in Dhaka today), and show the "not found in the sources" answer.
7. Publish the lot. Log in as the demo buyer, show the lot near the top of the board, and send a request.
8. Back as the farmer, accept the request. Show the lot marked reserved and the buyer's phone number now visible; as the buyer, show the farmer's number.
9. Close on the mobile view (360 px) and the sources and licences in the footer.
