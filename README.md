# FosholGhori (ফসলঘড়ি)

A bilingual web app that tells Bangladeshi smallholders how long a harvested lot will stay good which way of selling it pays most and which buyers want it.

[![Live demo](https://img.shields.io/badge/live_demo-open-0B2F3A?style=flat-square)](https://fosholghori.onrender.com/)
[![Demo video](https://img.shields.io/badge/demo_video-watch-0B2F3A?style=flat-square)](VIDEO_URL_PLACEHOLDER)
[![Hugging Face Space](https://img.shields.io/badge/Hugging_Face-Space-FFD21E?style=flat-square)](https://huggingface.co/spaces/mdsajib1473/fosholghori-harvest-shelf-life-advisor)

![Python 3.11](https://img.shields.io/badge/Python-3.11-3776AB?style=flat-square)
![Django 5.2](https://img.shields.io/badge/Django-5.2-092E20?style=flat-square)
![HTMX](https://img.shields.io/badge/HTMX-3366CC?style=flat-square)
![Tailwind CSS](https://img.shields.io/badge/Tailwind_CSS-06B6D4?style=flat-square)
![PostgreSQL with pgvector](https://img.shields.io/badge/PostgreSQL-pgvector-336791?style=flat-square)

![OpenAI gpt-oss](https://img.shields.io/badge/OpenAI-gpt--oss-10A37F?style=flat-square)
![Groq](https://img.shields.io/badge/Groq-inference-F55036?style=flat-square)
![Qwen 3.5 9B](https://img.shields.io/badge/Qwen-3.5--9B-615CED?style=flat-square)
![multilingual-e5-small embeddings](https://img.shields.io/badge/Embeddings-multilingual--e5--small-0B2F3A?style=flat-square)

![Hosted on Render and Neon](https://img.shields.io/badge/hosted_on-Render_%2B_Neon-0B2F3A?style=flat-square)
![Tests](https://img.shields.io/badge/tests-246_%283_skipped%29-2E7D32?style=flat-square)
[![MIT licence](https://img.shields.io/badge/licence-MIT-555555?style=flat-square)](LICENSE)
![Bangla and English](https://img.shields.io/badge/languages-Bangla_and_English-0B2F3A?style=flat-square)

![FosholGhori home page in Bangla at 1280 px: the headline asks how long harvested produce will stay good, with buttons for the quick check and registration beside a photo of tomatoes](docs/screenshots/home-hero-bangla-1280.png)

TechArenaX Vibe Coding Challenge Season 01, Theme 03 (Power Everyday Business), Category 2 (Agriculture and Local Supply Chains), duo entry.

## The problem

A farmer who has just harvested tomatoes must decide fast: sell nearby now, carry the lot to a better market, or hold it. Every choice uses shelf life, and heat uses it faster. Published post harvest loss estimates for fruit and vegetables in Bangladesh differ by study, so they are kept apart:

- Roughly **17% to 32%** (FAO figures, reported by The Business Standard).
- **23.6% to 43.5%** for 13 fruits and vegetables (Bangladesh Agricultural University study, as reported by The Financial Express).

Full citations are in [docs/CREDITS.md](docs/CREDITS.md).

## At a glance

| Item | Value |
|---|---|
| Crop profiles | 7 (tomato mature green, tomato red, brinjal, cauliflower, cabbage, banana, papaya) |
| Districts | 64, each with its own coordinates for the weather forecast |
| Indexed documents | 8 post harvest PDFs, 614 chunks |
| Languages | Bangla (default) and English |
| Automated tests | 246 (243 pass, 3 pgvector tests are skipped on SQLite) |
| Right passage in the top four | English 92 percent, Bangla 75 percent |
| Answered correctly (threshold 0.855) | English 83 percent, Bangla 62 percent |
| Answered wrongly | English 0 percent, Bangla 7 percent |

Retrieval figures: `manage.py eval_retrieval` on 10 Dec 2026, 50 labelled questions (27 English, 23 Bangla, some not answerable from the documents), as logged in [AGENT.md](AGENT.md). Labels for b06 and b07 were corrected after reading the passages; with b07's original label the Bangla figures are 62 percent in the top four and 50 percent answered correctly, and with both original labels 50 percent and 38 percent.

## What it does

- Estimates shelf life left for a lot from the Open-Meteo hourly weather of its district, with a labelled seasonal fallback.
- Compares selling now, a farther market and holding in taka, each with a Safe, Tight or Unsafe risk band and a recommendation.
- Answers handling questions only from cited documents, with title, page and link, or says "not found in the sources".
- Shows urgent lots to buyers; a farmer accepts or declines requests, and phone numbers appear only after acceptance.
- Works in Bangla and English, with Bangla digits in Bangla text.
- Gives the owner a Django admin (django-jazzmin) with status badges, search and a read only advice log.

| Quick check | Selling plan | Buyer board |
|---|---|---|
| ![Quick check result in English: 65 to 82 hours left for red tomato in Dhaka, Safe, with the timeline gauge](docs/screenshots/quick-check-result-english-1280.png) | ![Selling plan ledger in English: three options with net taka bars, risk and the recommended row marked](docs/screenshots/lot-selling-plan-ledger-english-1280.png) | ![Buyer board in English: four sample lots with crop photos, time left and risk, ordered by urgency](docs/screenshots/buyer-board-english-1280.png) |

| Cited advice | Phone view |
|---|---|
| ![Cited advice answer with the source snippets, title, page and link](docs/screenshots/advice.png) | ![Home page in Bangla at 360 px wide](docs/screenshots/home-phone-bangla-360.png) |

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

- Engine: FAO deterioration rates (Bulletin 152) scaled from each crop's storage life (Bulletin 151) and summed hour by hour over the weather.
- Retrieval: the top four chunks for the crop by pgvector similarity (multilingual-e5-small); Bangla questions are translated to English first; below the threshold no model is called.
- Providers: Groq answers first, the Space is the backup, and the passages alone are shown if both fail. A reply that cites no supplied passage is rejected.

Details: [ARCHITECTURE.md](ARCHITECTURE.md).

## Stack

| Layer | Choice |
|---|---|
| Web | Django 5.2 on Python 3.11, server rendered templates, HTMX, Tailwind CSS 3.4 |
| Data | Neon Postgres with pgvector, Postgres cache table |
| Language models | Groq (openai/gpt-oss-120b, gpt-oss-20b for translation), Qwen3.5-9B on a Hugging Face ZeroGPU Space |
| Embeddings | intfloat/multilingual-e5-small, 384 dimensions |
| Weather | Open-Meteo hourly forecast (CC BY 4.0) |
| Hosting | Render free web service, WhiteNoise for static files |
| Admin | django-jazzmin |

## Built to be trustworthy

- Every number (hours left, taka, risk) comes from the engine, never from a language model.
- Advice comes only from cited documents; otherwise the answer is "not found in the sources".
- No chemical treatment or pesticide advice: such passages are excluded at ingest and such replies are rejected.
- Every estimate and answer is labelled as an AI-generated estimate, not a guarantee, and sample data is labelled "sample".
- Phone numbers are shown only to the farmer and the buyer, and only after the farmer accepts.

## Engineering highlights

- A deterministic engine in [apps/engine/](apps/engine/) uses only the Python standard library, has its own unit tests and is kept apart from every language model call.
- Citation validation in [apps/knowledge/answer.py](apps/knowledge/answer.py) rejects replies with missing or unknown citations, the wrong language or chemical advice, and retrieval is measured by `manage.py eval_retrieval` on [labelled questions](data/eval/questions.csv).
- A provider fallback chain (Groq, then the Space, then retrieved passages only) caches every external call and says on the page which fallback is active.
- 246 tests run on SQLite with no network and no API keys, including an end to end acceptance story and a check that Bangla pages show Bangla digits only in visible text.
- Bandwidth aware media: photos are used at Commons' own sizes, lazy loaded except the one visible at load, and can be served from jsDelivr with a local fallback per image.

## Run it

```
git clone https://github.com/mdsajib1473/fosholghori-harvest-shelf-life-advisor.git fosholghori
cd fosholghori && python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
npm ci && npm run build:css
python manage.py test --settings=config.settings_test
python manage.py runserver
```

On Windows activate with `.venv\Scripts\activate`. The tests need no database or keys; the server needs a Postgres database with pgvector in `.env` and the migrate and seed steps in [docs/DEPLOY.md](docs/DEPLOY.md). With `DEMO_MODE=true` the login page offers one click logins as `demo_farmer` and `demo_buyer`.

More: [docs/DEPLOY.md](docs/DEPLOY.md) (setup and Render), [ARCHITECTURE.md](ARCHITECTURE.md), [AGENT.md](AGENT.md) (rules and progress log), [docs/CREDITS.md](docs/CREDITS.md), [docs/DEMO_SCRIPT.md](docs/DEMO_SCRIPT.md).

## Known limits

- Shelf life is an approximation from general FAO tables; humidity, variety, damage, disease and ethylene are not modelled.
- Cabbage uses a cold storage life, so ambient estimates look long (a caution note is shown); brinjal has a single life value.
- Bangla questions are matched against mostly English documents, so Bangla retrieval is weaker (see At a glance).
- Prices and transport costs are entered by the user or are sample values labelled "sample".
- Free tiers: Groq can return HTTP 429 under bursts (one retry, then the Space), the Space and Render sleep when idle, and Open-Meteo free use is non-commercial.
- No Content-Security-Policy yet, and advice questions are stored with their user without a retention period.
- Planned, not built: pooling small lots from several farmers, and admin dashboard cards.

## About the author

[GitHub](https://github.com/mdsajib1473), [LinkedIn](https://www.linkedin.com/in/sajib1473).

## Licence

Code: MIT, see [LICENSE](LICENSE). Photos, fonts, data and document credits: [docs/CREDITS.md](docs/CREDITS.md).
