# Architecture: FosholGhori

This file describes how the system is built. Rules and phase plans live in AGENT.md.

## 1. Overview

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

The web process never loads a model. All model work happens in Groq, in the Space, or offline on the owner's PC.

## 2. Components

| Layer | Choice | Reason |
|---|---|---|
| Web | Django 5.2 LTS, templates, HTMX, Tailwind CLI | One deployable unit, familiar stack |
| Admin | django-jazzmin 4.0.0 | Better admin with little code. Checked with Django 5.2 in phase 1 |
| Database | Neon Postgres with pgvector | Relations and vectors in one place |
| Cache | Django DatabaseCache | No extra service |
| Hosting | Render free web service | Sleeps after 15 idle minutes and wakes in about a minute, so UptimeRobot pings it |
| Model service | Hugging Face ZeroGPU Space with Gradio | Free GPU in a small daily quota. Free accounts can host 2 such Spaces |
| Embeddings | intfloat/multilingual-e5-small, 384 dimensions | Chunks embedded offline; queries embedded by the Space /embed endpoint on CPU |
| Answer LLM | Groq, openai/gpt-oss-120b first; openai/gpt-oss-20b translates Bangla questions for retrieval | Fast and reliable for judging |
| Weather | Open-Meteo | No key. Free for non commercial use, CC BY 4.0 attribution required |

## 3. Repository structure

```
fosholghori/
  manage.py
  requirements.txt              web dependencies only
  requirements-ingest.txt       sentence-transformers, pdf parsing, used offline
  package.json                  Tailwind build, vendored HTMX, Noto Sans Bengali, Lucide icons
  tailwind.config.js            design tokens (AGENT.md section 8)
  .env.example
  .gitignore                    .env, data/sources/, node_modules, static build output, SQLite files
  render.yaml
  build.sh
  README.md                     short front page
  docs/                         DEPLOY.md (setup and Render), CREDITS.md (sources, licences, photo credits), DEMO_SCRIPT.md, screenshots/
  BANGLA_STRINGS.md             every Bangla interface string, for proofreading
  config/                       settings.py, settings_test.py, urls.py, wsgi.py, asgi.py
  apps/
    accounts/                   user, role, profile, forms, views (login, register, demo login),
                                decorators.py (role checks), demo.py,
                                management/commands/seed_demo.py (run by hand, never from build.sh)
    lots/                       District, Crop, Lot, SaleOption, views, forms, services.py, urls.py,
                                management/commands/seed_reference.py, tests.py, test_lots.py
    engine/                     shelf_life.py, rescue.py (no Django imports), tests.py
    weather/                    client.py, seasonal.py, tests.py,
                                management/commands/build_seasonal_table.py
    knowledge/                  models, ingest.py, retrieval.py, prompts.py, answer.py, translation.py,
                                providers/ (base.py, groq.py, space.py),
                                management/commands/ingest_sources.py, eval_retrieval.py,
                                tests.py, test_answer.py
    market/                     BuyRequest, board views, services.py, forms.py, urls.py, tests.py, test_story.py
    common/                     cache_service.py, i18n.py, home_media.py (home photos and credits), templatetags/ui.py, throttle.py, sanitize.py,
                                admin_badges.py, context_processors.py, views.py (home, language, healthz,
                                styleguide), tests.py, test_language.py, test_hardening.py
  templates/                    base.html, home.html, styleguide.html, 403.html, 404.html, 500.html,
                                accounts/ (login.html, register.html),
                                lots/ (quick.html, _quick_panel.html, _shelf_life.html, dashboard.html,
                                lot_form.html, lot_detail.html, _plan_panel.html, _advice_panel.html),
                                market/ (board.html, _board_results.html, request_form.html, my_requests.html,
                                _request_status.html, _phone.html), components/, icons/ (Lucide SVGs, ISC)
  static/                       src/app.css (Tailwind input), vendor/ (htmx; fonts: Anek Bangla and Hind Siliguri made by scripts/make_fonts.py, Noto Sans Bengali fallback), img/ (home/ with the six home page photos; fosholghori-logo-source.png, the untouched logo source; logo-80.png, favicon.ico, apple-touch-icon.png, icon-192.png and icon-512.png made from it by scripts/make_icons.py; logo.svg, the old placeholder, now unused);
                                build/ is generated and gitignored
  scripts/                      check_contrast.py (WCAG AA check of token pairs), vendor.js (copies npm assets), make_icons.py (nav logo and favicons from the logo source, needs Pillow)
  space/                        app.py, requirements.txt, README.md (the Hugging Face Space)
  data/
    sources.csv                 committed metadata
    seasonal_temperature.json   seasonal fallback, built by build_seasonal_table
    sources/                    PDFs, gitignored
    eval/questions.csv          retrieval evaluation set (also_accept column: other file:page pairs that answer a question)
  AGENT.md
  ARCHITECTURE.md
```

## 4. Data model

| Model | Key fields |
|---|---|
| User | role (farmer or buyer), district, phone (11 digit Bangladeshi mobile, stored in ASCII digits) |
| District | name_en, name_bn, latitude, longitude, division, source_url |
| Crop | slug, name_en, name_bn, maturity, ref_temp_low, ref_temp_high, life_days_low, life_days_high, min_safe_temp (nullable), source_url, min_safe_temp_source_url, note |
| Lot | farmer, crop, quantity_kg, harvested_at, district, storage_condition, status, is_sample, created_at, updated_at |
| SaleOption | lot, kind (now, market, hold), label, price_per_kg, transport_cost, other_cost, travel_hours, hold_hours, condition, is_sample |
| SourceDocument | file_name, title, publisher, year, url, language, licence_note, crops, page_count, content_hash, ingested_at |
| Chunk | document, page, position, text, crop_tags, topic_tags, embedding vector(384) |
| AdviceLog | user, lot, question, language, retrieved_chunk_ids, cited_chunk_ids, retrieval_mode, translated, provider, status, created_at |
| BuyRequest | lot, buyer, quantity_kg, offered_price (taka per kg), message, status, is_sample, created_at, decided_at. At most one pending request per buyer and lot |

Lot status: draft, listed, reserved, closed. BuyRequest status: pending, accepted, declined. A lot is hidden from the board when its pessimistic remaining life is zero or less.

Phone numbers are shown to the other party only after a request is accepted.

## 5. Shelf life engine

Relative deterioration rate r(T), from FAO Agricultural Services Bulletin 152 Table 1 (https://www.fao.org/4/y5431e/y5431e04.htm). It describes a non chilling sensitive commodity and is used here as an approximation.

| Segment (C) | Q10 | r at segment start | r at segment end |
|---|---|---|---|
| 0 to 10 | 3.0 | 1.0 | 3.0 |
| 10 to 20 | 2.5 | 3.0 | 7.5 |
| 20 to 30 | 2.0 | 7.5 | 15.0 |
| 30 to 40 | 1.5 | 15.0 | 22.5 |

Inside a segment: r(T) = r_start * Q10 ^ ((T - T_start) / 10). Clamp temperatures to 0 to 40 C and show a warning when clamped.

Life at temperature T: L(T) = L_ref * r(T_ref) / r(T), where T_ref is the midpoint of the reference temperature range. Compute it for the low and the high L_ref.

Life used over a timeline is the sum over hours of 1 / (L(T_hour) * 24). Hours since harvest use Open-Meteo past data (up to the last 72 hours). Future hours use the forecast. Remaining life is found by walking the timeline until the sum reaches 1. Past the forecast horizon, repeat the last full day.

Effective temperature = air temperature + storage condition offset. Offsets are design assumptions, not sourced values, are set in settings, and are labelled as assumptions in the interface. Defaults: shade 0, open sun +5, closed vehicle +8.

If the effective temperature is below min_safe_temp, do not extend life and show a chilling injury warning.

Check values for tests:

| Case | Expected |
|---|---|
| Red tomato, reference 8 to 10 C, life 8 to 10 days, constant 25 C | 2.03 to 2.53 days |
| Cauliflower, reference 0 C, life 21 to 28 days, constant 20 C | 2.80 to 3.73 days |

Not modelled: humidity, variety, damage, disease, ethylene. The interface says so and links the method note.

### Seed values

Sources: FAO Bulletin 151 Table 5 (https://www.fao.org/4/y4893e/y4893e06.htm) for temperature, humidity and storage life, and Bulletin 152 Table 2 (https://www.fao.org/4/y5431e/y5431e04.htm) for lowest safe temperature. Verify every value against the page before seeding.

| Crop | Reference temp (C) | Life (days) | Lowest safe temp (C) | Note |
|---|---|---|---|---|
| Tomato, mature green | 12.5 to 15 | 14 to 21 | 13 | |
| Tomato, red | 8 to 10 | 8 to 10 | 10 | |
| Brinjal | 8 to 12 | 7 | 10 | Another FAO page lists 7. The conservative 10 is used |
| Cauliflower | 0 | 21 to 28 | none | Not chilling sensitive |
| Cabbage | 0 | 150 to 180 | none | Cold storage figure. Ambient results look too long (14 to 17 days at 25 C); the owner kept it with a caution note on the result |
| Banana | 13 to 15 | 7 to 28 | 13 | Table 5 has one combined Banana - Plantain row and no dessert banana row (checked in phase 1) |
| Papaya | 7 to 13 | 7 to 21 | 10 | Another FAO page lists 7. The conservative 10 is used |

## 6. Rescue plan

For each option: revenue = price_per_kg * quantity_kg. Net = revenue minus transport_cost minus other_cost.

Life used by an option = life used up to now plus life used during travel_hours or hold_hours, computed for the low and the high bounds under that option's storage condition.

Risk band uses the pessimistic bound: Safe below 0.6, Tight from 0.6 to 0.9, Unsafe above 0.9. These thresholds are design choices, stored in settings, and shown in the method note.

Break even loss of an alternative against selling now: 1 minus (net_now + cost_alt) divided by revenue_alt. If it is zero or negative, the alternative never beats selling now.

Recommendation: the highest net among options that are not Unsafe, ties broken by lower risk. If every option is Unsafe, recommend selling as soon as possible and say why. The recommendation is computed by the engine, never by an LLM.

Risk is always shown as text and an icon as well as color.

## 7. Retrieval and answering

Ingest (offline, on the owner's PC):

1. Read data/sources.csv and the PDFs in data/sources/.
2. Extract text per page, chunk about 350 words with 60 overlap, keep page numbers.
3. Tag each chunk with crops and topics from keyword lists in settings.
4. Remove sentences that name a chemical treatment (keyword list in settings). Drop the chunk when they were more than CHEMICAL_MAX_SHARE of its words or fewer than CHUNK_MIN_WORDS remain. Drop chunks with an e-mail address or a Bangladeshi mobile number.
5. Embed with "passage: " prefix and write to Neon. A rerun skips files whose SHA-256 is unchanged.

Query:

1. Normalize the question, strip HTML, apply the rate limit, detect language, take the crop from the lot.
2. Bangla questions are translated to English (GROQ_TRANSLATE_MODEL through the provider chain, cached 30 days). If translation fails everywhere, the lexical fallback runs on the Bangla text.
3. Embed the question with "query: " prefix through the Space /embed endpoint, cached 30 days.
4. Cosine search over chunks filtered by crop. Take the top 4 (RETRIEVAL_TOP_K).
5. If the best score is below RETRIEVAL_THRESHOLD (0.855, set by the owner from the evaluation set on 8 Dec 2026), answer "not found in the sources" with no LLM call.
6. Build the prompt: system rules (and a fixed Bangla glossary for Bangla answers), then question and passages inside BEGIN DATA and END DATA markers, each passage with an id and cut to about 1500 characters at a sentence boundary.
7. Provider returns JSON with the answer text and the cited passage ids.
8. Reject the reply if it cites no supplied id or an unknown id, is in the wrong language, contains chemical treatment words, or quotes a paraphrase only source for more than 25 words. A rejected reply counts as a provider failure. When every provider fails, show the passages instead.
9. Show the answer, the cited snippets (at most 300 characters each) with title, page and link, the provider used, and the disclaimer. Write AdviceLog.
10. Cache by PROMPT_VERSION, crop, normalized question and language for 7 days.

## 8. Provider chain and fallbacks

Order is set by PROVIDER_ORDER (default groq, space).

| Failure | Behavior |
|---|---|
| Space /embed fails | Lexical fallback: crop and topic filter with Postgres full text rank over the chunks, using a small bilingual topic keyword map. A banner says semantic search is off |
| Groq fails, times out or returns HTTP 429 | One retry after Retry-After when it is at most 20 s, then try the Space |
| Space fails or quota ends | Show the retrieved passages only, labelled retrieval only |
| Both fail and no passages | "Not found in the sources" |
| Open-Meteo fails | District division seasonal temperature from a config file, labelled as fallback |
| Model reply is malformed or fails validation | Treated as a provider failure |
| Bangla translation fails everywhere | Lexical search on the Bangla question, with the same banner |

## 9. Space contract

The Space is a Gradio app in space/. Calls from Django use gradio_client with the owner's HF_TOKEN, so usage counts against that account's daily ZeroGPU quota (5 minutes on a free account). This is why Groq answers first and the Space is the showcase and backup.

| Endpoint | Runs on | Input | Output |
|---|---|---|---|
| /embed | CPU, no GPU decorator | text, mode | 384 floats |
| /answer | GPU decorator, GPU_DURATION seconds (default 60) | messages as JSON text, language | JSON text |

Qwen3.5 starts in thinking mode, so the Space must turn thinking off. Free hosting of ZeroGPU Spaces needs a verified email and an account older than 30 days, and works only with the Gradio SDK. Free Spaces sleep after inactivity, so UptimeRobot also pings the Space URL.

## 10. Caching

All external calls go through common/cache_service.py, which wraps Django's DatabaseCache (createcachetable). Keys are SHA-256 over normalized parts.

| Call | TTL setting |
|---|---|
| Open-Meteo hourly data per district | 1 hour |
| Query embedding | 30 days |
| Bangla question translation | 30 days |
| Advice answer | 7 days |

Rate limit counters use the same cache.

## 11. Internationalization

common/i18n.py holds a dictionary with bn and en strings and a template tag. The language comes from a cookie, default bn, and a toggle view switches it. Crop and district names come from name_bn and name_en. A filter converts digits to Bangla digits when the language is bn; number fields accept Bangla or ASCII digits and store ASCII. Links, form values sent to the server, phone numbers in tel: links and model names keep ASCII digits. Tests check that every key exists in both languages, that every key used in templates and code exists, and that rendered Bangla pages show Bangla digits in visible text only.

## 12. Frontend

Server rendered pages. HTMX swaps partials for the quick check, the rescue plan, the advice panel and the buyer board filters; every form also works without JavaScript. Results regions use aria-live, and after a swap focus moves to the first invalid field or to the new result. A failed HTMX request shows an error note in the form, which also mentions that the free server may be waking. Forms have labels and inline errors. Touch targets are at least 44 px. The layout is designed for a 360 px phone first. The CSRF token is sent through hx-headers on the body. A small inline script in base.html does the focus and error handling.

## 13. Admin

django-jazzmin with FosholGhori branding, icons and menu order. List views have filters, search and status badges. SaleOption is an inline on Lot. AdviceLog is read only. SourceDocument shows chunk counts. Admin is for the owner only (staff accounts).

## 14. Deployment

| Piece | Setup |
|---|---|
| Render | Web service from the GitHub repo, build.sh (pip install, npm ci, Tailwind build, collectstatic, migrate and createcachetable over DATABASE_URL_UNPOOLED, seed_reference), gunicorn with 1 worker, 4 threads, timeout 120 |
| Neon | One production branch for both the live site and local work, pgvector enabled per database |
| Hugging Face | One Gradio ZeroGPU Space with the Qwen model set by MODEL_ID |
| UptimeRobot | Monitors the Render /healthz/ URL and the Space URL. /healthz/ does not touch the database |

## 15. Environment variables

DJANGO_SECRET_KEY, DEBUG, ALLOWED_HOSTS, CSRF_TRUSTED_ORIGINS, DATABASE_URL, DATABASE_URL_UNPOOLED, GROQ_API_KEY, GROQ_MODEL, GROQ_TRANSLATE_MODEL, HF_TOKEN, HF_SPACE_ID, PROVIDER_ORDER, DEMO_MODE, RATE_LIMIT_ADVICE_PER_HOUR, RETRIEVAL_THRESHOLD.

Optional: HOME_MEDIA_CDN (jsDelivr base URL for the home page photos, pinned to a commit; empty serves them from WhiteNoise), GROQ_TIMEOUT (20 s), SPACE_TIMEOUT (90 s), OPEN_METEO_TIMEOUT (8 s), EMBEDDER (space when HF_SPACE_ID is set, else local), SECURE_SSL_REDIRECT (on when DEBUG is off). Render sets RENDER_EXTERNAL_HOSTNAME, which is added to ALLOWED_HOSTS and CSRF_TRUSTED_ORIGINS. render.yaml sets PYTHON_VERSION 3.11.9.

The Space has its own variables: MODEL_ID, MAX_NEW_TOKENS, GPU_DURATION.

## 16. Testing

| Area | Approach |
|---|---|
| Engine | Unit tests for check values, segment continuity, clamping, chilling, break even, risk boundaries |
| Weather | Mocked HTTP, fallback path |
| Retrieval | Evaluation set of at least 15 answerable and 5 unanswerable questions in Bangla and English, reporting hit rate at 4 and false answer rate. Needs Postgres |
| Providers | Mocked, one test per row of the fallback table |
| Permissions | A farmer cannot see another farmer's lots or a buyer's contact before acceptance |
| i18n | Every key present in both languages, every key used exists, Bangla digits only in visible text on rendered Bangla pages |
| Hardening | 403, 404 and 500 pages without details, CSRF enforced, production settings and the secret key guard checked in a subprocess |
| Flow | The full acceptance story as one integration test |

## 17. Known limits

1. Shelf life is an approximation from a general FAO table, not a measurement.
2. Prices and transport costs are entered by the user, or are sample values.
3. The free Space has a few GPU minutes a day and may be cold.
4. Bangla questions are matched to mostly English documents, so retrieval quality is measured and reported, not assumed.
5. Render free wakes slowly if the monitor misses a ping.
6. Open-Meteo free access is for non commercial use and needs attribution.
