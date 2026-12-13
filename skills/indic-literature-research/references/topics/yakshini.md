# Topic sheet: Yakshini, Apsara and Pari sadhana

Research goal set by Ved (Dec 2026): find, across all available texts, the simplest documented method for yakshini or pari/apsara siddhi, and compare methods fairly.
This sheet is the vocabulary and the starting map. Add to it as research finds new terms and books (with sources).

## 1. Search vocabulary (run each through `variants.py`)

| Concept | Devanagari (main + common variants) | Gujarati | Roman forms in catalogues |
|---|---|---|---|
| yakshini | यक्षिणी, यक्षणी, यक्षिनी, यक्षिणि, जक्षिणी, जखणी, यक्षी, यक्षिणियाँ / यक्षिणियों (plural) | યક્ષિણી, જખણી | yakshini, yakshni, yakshinee, yaksini, yakshi, yakṣiṇī |
| apsara | अप्सरा, अप्सराएँ, अपसरा | અપ્સરા | apsara, apsra |
| pari (fairy, Islamic/Sufi strand) | परी, लालपरी, जिन्नपरी, परियाँ | પરી | pari, pari sadhana, lal pari |
| kinnari / gandharvi / nayika | किन्नरी, गन्धर्वी, नायिका, अष्टनायिका | | kinnari, nayika |
| karna-pishachini (related, risky class) | कर्णपिशाचिनी, कर्ण पिशाचिनी | | karna pishachini |
| bhutini / yogini (related) | भूतिनी, योगिनी, चेटिका | | bhutini, yogini |
| the practice | साधना, साधन, सिद्धि, प्रयोग, विधि, विधान, अनुष्ठान, उपासना, पुरश्चरण | સાધના, સિદ્ધિ | sadhana, sadhna, siddhi, prayog |
| result words | प्रत्यक्ष, दर्शन, आगमन, सिद्ध, वश, प्रसन्न | | |
| relationship roles in texts | माता, भगिनी (बहन), पत्नी / भार्या, दासी, सखी | | |
| Islamic strand | हमजाद, जिन्न / जिन्नात, मुवक्किल, अमल / अमलियात, चिल्ला | | hamzad, jinn, amliyat, chilla |

## 2. Names to search (each name + "यक्षिणी")

- **Bhūtaḍāmara Tantra — 8 yakshinis**: सुरसुन्दरी, मनोहारिणी, कनकावती (कनकमती), कामेश्वरी, रतिप्रिया, पद्मिनी, नटी, अनुरागिणी (list as given in the Jayākhya Saṃhitā introduction citing the Bhūtaḍāmara; jainqq.org p.34).
- **Uḍḍāmareśvara Tantra — 36 yakshinis** (the longer list). Names reported include सुरसुन्दरी, मनोहारिणी, कनकावती, रतिकरी, कामेश्वरी, नटी, अनुरागिणी, मालिनी, शतपत्रिका, सुलोचना, शोभा, कपालिनी, वरयक्षिणी, मनोहरा, प्रमोदा, नखकेशी, भामिनी, पद्मिनी, स्वर्णावती, रतिप्रिया. Build the full 36 from the Sanskrit text itself, not from web lists (they disagree).
- Others seen in Hindi book contents: धनदा, चण्डवेगा, विशाला, महामाया, चन्द्रिका, रक्तकम्बला, विजया, मातंगी, उच्छिष्ट, अन्नपूर्णा, लक्ष्मी, मानिनी, विकला, क्षीर, भोग, वशीकरण, प्रेतहरा (from an archive.org full-text hit listing "… यक्षिणी साधन" headings).
- Apsaras: उर्वशी, रम्भा, मेनका, तिलोत्तमा, घृताची, मञ्जुघोषा, शशि-देवी (शशिदेवी) — check each.

## 3. Key texts to locate (priority order)

| Text | Why | Starting points |
|---|---|---|
| उड्डामरेश्वर तन्त्र (Uḍḍāmareśvara) | Main classical yakshini source (36) | `ia.py fts "उड्डामरेश्वर"`, also "उड्डीश" (Uḍḍīśa Tantra is related — in Ved's Drive: Chowkhamba ed. with Hindi commentary) |
| भूतडामर तन्त्र (Bhūtaḍāmara) | 8 yakshinis, also kātyāyanīs, nāginīs; Drive has S.N. Khandelwal Hindi ed. | 84000.co English (Tibetan recension) to cross-check |
| रुद्रयामल extracts / यक्षिणी-कल्प | Numbered yakshini mantra list (archive.org: `Rudra-Yamala_Tantra`, `RudrayamalaTantram_201712` hit "सुरसुन्दरी यक्षिणी … आगच्छ सुरसुन्दरि स्वाहा") | `ia.py inside RudrayamalaTantram_201712 यक्षिणी` |
| तन्त्रराज तन्त्र, मन्त्रमहोदधि, कक्षपुट (Siddha Nāgārjuna) | Other classical lists / prayogas | check each with `fts` |
| Modern Hindi compilations | Practice detail (Shrimali "Mantra Rahasya", Ranadhir/Ajay Uttam "Yakshini Tantra", "Maha Yakshini Sadhanam" Jwala Prasad Mishra, Rajesh Dikshit "Yakshini Bhairava Siddhi") | many already in Ved's Drive; also on archive.org |
| Pari / Islamic | "Lal Pari Sadhana" (Drive), Islami Tantra Shastra (Asgar Ali), Amliyat-e-Ashrafi, Tantrik Behel "Muslim Tantra" | Different tradition — compare separately |

archive.org identifiers already seen (Dec 2026): `maha-yakshini-sadhanam-pt.-jwala-prasad-mishra` (san), `apsara-yakshini-rehsaya-khand`, `20230212_20230212_0822` (तंत्र कौमुदी अप्सरा यक्षिणी खंड, Ajay Uttam), `20230112_20230112_0339` (यक्षिणी तँत्र), `rook_yakshini-bhutini-sadhana-aur-devi-siddhiya-by-kanakvati-shobhana-haridwar-ranadhir-publication`, `jvnz-yakshini-bhiarava-siddhi-rajesh-dikshit`, `mantra-rahasya` (Shrimali), `kama-kala-vilas-arthur-avalon`, `surasundari-yakshini-mantra-sadhana`.

## 4. What to extract for every method found (one row each)

| Field | Example values |
|---|---|
| Being + source (id, page, tier) | सुरसुन्दरी, RudrayamalaTantram leaf 412 / p.398, tier 2 |
| Mantra (verified from page image) | exact text + decoded form |
| Duration | 1 day … 1 year; "until she appears" |
| Daily count / total | e.g. 1 mala/day; 1,000 × 30 days; lakh |
| Time | midnight, pre-dawn, eclipse, specific tithi/weekday |
| Place | home / temple / riverbank / forest / cremation ground (श्मशान) / under a tree (वट, अशोक, बिल्व) |
| Materials | flowers, incense (गुग्गुल), lamp, food offering, mala type, clothes, asana |
| Preconditions | guru diksha required? purity rules, diet, celibacy |
| Restrictions | silence, isolation, fasting, no sleep |
| Promised result and relation | appears as mother / sister / wife / servant; gives wealth/knowledge |
| Warnings in the text | "if wrong, harm/madness", what not to ask |
| Risk flags (ours) | night outdoors, cremation ground, fasting, sleep loss, toxic substances |

**"Easiest" ranking** — compare on: total time, daily effort, place (home beats outdoors), materials, need for a guru, restrictions, risk flags. Present the table and the reasoning; don't claim any method works.

## 5. First queries to run

```
python3 ladder.py archive यक्षिणी अप्सरा परी "कर्णपिशाचिनी" --save ladder.json     # all rounds, ~40 min
python3 ia.py fts यक्षिणी --variants --pages 2 --save fts_yakshini.json
python3 ia.py fts "यक्षिणी साधना" "यक्षिणी सिद्धि" "सुरसुन्दरी यक्षिणी" "अप्सरा साधना" "परी साधना" --pages 2 --save fts_phrases.json
python3 ia.py fts "उड्डामरेश्वर" "भूतडामर" "यक्षिणी कल्प" --pages 2 --save fts_texts.json
```
Then shortlist ~10 books (tiers 1–2 first), `ia.py pages` each, `textcheck.py`, `fuzzygrep.py … --terms-file yakshini_terms.txt`.
