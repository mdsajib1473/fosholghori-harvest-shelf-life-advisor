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
| Admin | django-jazzmin | Better admin with little code. Version 3.0.3 lists Django 5.2 support, verify in phase 1 |
| Database | Neon Postgres with pgvector | Relations and vectors in one place |
| Cache | Django DatabaseCache | No extra service |
| Hosting | Render free web service | Sleeps after 15 idle minutes and wakes in about a minute, so UptimeRobot pings it |
| Model service | Hugging Face ZeroGPU Space with Gradio | Free GPU in a small daily quota. Free accounts can host 2 such Spaces |
| Embeddings | intfloat/multilingual-e5-small, 384 dimensions | Bangla questions against English passages, small enough for CPU |
| Fallback LLM | Groq, openai/gpt-oss-120b | Fast and reliable for judging |
| Weather | Open-Meteo | No key. Free for non commercial use, CC BY 4.0 attribution required |

## 3. Repository structure

```
fosholghori/
  manage.py
  requirements.txt              web dependencies only
  requirements-ingest.txt       sentence-transformers, pdf parsing, used offline
  .env.example
  .gitignore                    .env, data/sources/, node_modules, static build output
  render.yaml
  build.sh
  config/                       settings.py, settings_test.py, urls.py, wsgi.py
  apps/
    accounts/                   user, role, profile, decorators.py (role checks), demo.py,
                                management/commands/seed_demo.py (run by hand, never from build.sh)
    lots/                       District, Crop, Lot, SaleOption, views, forms, services.py, urls.py
                                test_lots.py
    engine/                     shelf_life.py, rescue.py (no Django imports)
    weather/                    client.py, seasonal.py,
                                management/commands/build_seasonal_table.py
    knowledge/                  models, retrieval.py, prompts.py, answer.py, translation.py, test_answer.py,
                                providers/ (base.py, groq.py, space.py),
                                management/commands/ingest_sources.py, eval_retrieval.py
    market/                     BuyRequest, board views, services.py, forms.py, urls.py, tests.py, test_story.py
    common/                     cache_service.py, i18n.py, templatetags, throttle.py, sanitize.py, admin_badges.py
  templates/                    lots/ (quick check, _shelf_life.html, dashboard.html, lot_form.html,
                                lot_detail.html, _plan_panel.html, _advice_panel.html),
                                market/ (board.html, _board_results.html, request_form.html, my_requests.html,
                                _request_status.html, _phone.html), components/ (including stat, step, lang_toggle)
  static/
  space/                        app.py, requirements.txt (the Hugging Face Space)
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
| User | role (farmer or buyer), district, phone |
| District | name_en, name_bn, latitude, longitude, division |
| Crop | name_en, name_bn, maturity, ref_temp_low, ref_temp_high, life_days_low, life_days_high, min_safe_temp (nullable), source_url |
| Lot | farmer, crop, quantity_kg, harvested_at, district, storage_condition, status, is_sample |
| SaleOption | lot, kind (now, market, hold), label, price_per_kg, transport_cost, other_cost, travel_hours, hold_hours, condition, is_sample |
| SourceDocument | title, publisher, year, url, language, licence_note |
| Chunk | document, page, text, crop_tags, topic_tags, embedding vector(384) |
| AdviceLog | user, lot, question, language, retrieved_chunk_ids, provider, status, created_at |
| BuyRequest | lot, buyer, quantity_kg, offered_price, message, status |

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
| Cabbage | 0 | 150 to 180 | none | Cold storage figure. Report implausible ambient results to the owner |
| Banana | 13 to 15 | 7 to 28 | 13 | The row seen was the plantain row. Confirm the dessert banana row |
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
4. Exclude chunks about chemical treatments using a keyword list in settings.
5. Embed with "passage: " prefix and write to Neon.

Query:

1. Normalize the question, detect language, pick the crop from the lot or the question.
2. Embed the question with "query: " prefix through the Space /embed endpoint, cached.
3. Cosine search over chunks filtered by crop. Take the top 4.
4. If the best score is below the threshold (tuned from the evaluation set), answer "not found in the sources" with no LLM call.
5. Build the prompt: system rules, then question and passages inside BEGIN DATA and END DATA markers, each passage with an id.
6. Provider returns JSON with the answer text and the cited passage ids.
7. Reject the reply if it cites no supplied id or an unknown id. Show the passages instead.
8. Show the answer, the cited snippets (at most 300 characters each) with title, page and link, the provider used, and the disclaimer. Write AdviceLog.
9. Cache by crop, normalized question and language.

## 8. Provider chain and fallbacks

Order is set by PROVIDER_ORDER (default groq, space).

| Failure | Behavior |
|---|---|
| Space /embed fails | Lexical fallback: crop and topic filter with Postgres full text rank over the chunks, using a small bilingual topic keyword map. A banner says semantic search is off |
| Groq fails or times out | Try the Space |
| Space fails or quota ends | Show the retrieved passages only, labelled retrieval only |
| Both fail and no passages | "Not found in the sources" |
| Open-Meteo fails | District division seasonal temperature from a config file, labelled as fallback |
| Model reply is malformed | Treated as a provider failure |

## 9. Space contract

The Space is a Gradio app in space/. Calls from Django use gradio_client with the owner's HF_TOKEN, so usage counts against that account's daily ZeroGPU quota (5 minutes on a free account). This is why Groq answers first and the Space is the showcase and backup.

| Endpoint | Runs on | Input | Output |
|---|---|---|---|
| /embed | CPU, no GPU decorator | text, mode | 384 floats |
| /answer | GPU decorator with a short duration | messages, language | JSON text |

Qwen3.5 starts in thinking mode, so the Space must turn thinking off. Free hosting of ZeroGPU Spaces needs a verified email and an account older than 30 days, and works only with the Gradio SDK. Free Spaces sleep after inactivity, so UptimeRobot also pings the Space URL.

## 10. Caching

All external calls go through common/cache_service.py, which wraps Django's DatabaseCache (createcachetable). Keys are SHA-256 over normalized parts.

| Call | TTL setting |
|---|---|
| Open-Meteo hourly data per district | 1 hour |
| Query embedding | 30 days |
| Advice answer | 7 days |

Rate limit counters use the same cache.

## 11. Internationalization

common/i18n.py holds a dictionary with bn and en strings and a template tag. The language comes from a cookie, default bn, and a toggle view switches it. Crop and district names come from name_bn and name_en. A filter converts digits to Bangla digits when the language is bn. Every key must exist in both languages, and a test enforces it.

## 12. Frontend

Server rendered pages. HTMX swaps partials for the rescue plan, the advice panel, the buyer board filters and the request actions. Results regions use aria-live. Forms have labels and inline errors. Touch targets are at least 44 px. The layout is designed for a 360 px phone first. The CSRF token is sent through hx-headers on the body.

## 13. Admin

django-jazzmin with FosholGhori branding, icons and menu order. List views have filters, search and status badges. SaleOption is an inline on Lot. AdviceLog is read only. SourceDocument shows chunk counts. Admin is for the owner only (staff accounts).

## 14. Deployment

| Piece | Setup |
|---|---|
| Render | Web service from the GitHub repo, build.sh (install, Tailwind build, collectstatic, migrate), gunicorn with 1 worker, 4 threads, timeout 120 |
| Neon | One production branch for both the live site and local work, pgvector enabled per database |
| Hugging Face | One Gradio ZeroGPU Space with the Qwen model set by MODEL_ID |
| UptimeRobot | Monitors the Render /healthz/ URL and the Space URL. /healthz/ does not touch the database |

## 15. Environment variables

DJANGO_SECRET_KEY, DEBUG, ALLOWED_HOSTS, CSRF_TRUSTED_ORIGINS, DATABASE_URL, GROQ_API_KEY, GROQ_MODEL, HF_TOKEN, HF_SPACE_ID, PROVIDER_ORDER, DEMO_MODE, RATE_LIMIT_ADVICE_PER_HOUR, RETRIEVAL_THRESHOLD

## 16. Testing

| Area | Approach |
|---|---|
| Engine | Unit tests for check values, segment continuity, clamping, chilling, break even, risk boundaries |
| Weather | Mocked HTTP, fallback path |
| Retrieval | Evaluation set of at least 15 answerable and 5 unanswerable questions in Bangla and English, reporting hit rate at 4 and false answer rate. Needs Postgres |
| Providers | Mocked, one test per row of the fallback table |
| Permissions | A farmer cannot see another farmer's lots or a buyer's contact before acceptance |
| i18n | Every key present in both languages |
| Flow | The full acceptance story as one integration test |

## 17. Known limits

1. Shelf life is an approximation from a general FAO table, not a measurement.
2. Prices and transport costs are entered by the user, or are sample values.
3. The free Space has a few GPU minutes a day and may be cold.
4. Bangla questions are matched to mostly English documents, so retrieval quality is measured and reported, not assumed.
5. Render free wakes slowly if the monitor misses a ping.
6. Open-Meteo free access is for non commercial use and needs attribution.
