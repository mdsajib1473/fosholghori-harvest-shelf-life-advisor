# Credits, sources and licences

Every attribution the licences require. The page footer ("Sources and credits") shows the same photo credits.

## Post harvest loss figures

The two published ranges come from different studies and are never merged:

- Roughly 17 to 32 percent: FAO figures reported by The Business Standard (https://www.tbsnews.net/bangladesh/bangladesh-wastes-34-food-annually-experts-1249056).
- 23.6 to 43.5 percent for 13 fruits and vegetables: Hassan, M. K., Chowdhury, B. L. D. and Akhter, N., Bangladesh Agricultural University, "Post-Harvest Loss Assessment: A Study to Formulate Policy for Loss Reduction of Fruits and Vegetables and Socio-economic Uplift of the Stakeholders", as reported by UNB in The Financial Express (8 October 2011, https://today.thefinancialexpress.com.bd/print/post-harvest-wastage-costs-country-tk-3442b-a-year) and The Daily Star (https://online91.thedailystar.net/news-detail-205621). This is a news report of the study, not the study itself, and it is kept separate from the 17 to 32 percent FAO figure.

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
