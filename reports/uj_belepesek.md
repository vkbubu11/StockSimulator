# Két új long belépési szabály (#78)

Készíti: `python research/long_entries.py --build`, majd `python research/long_entries.py`. Szabályok: `strategy/long_entries.py`.

Tesztidőszak: 2016-01-04 – 2026-06-11, 2625 tőzsdenap. Hiányos árfolyamú nap: nincs. Jogosult cég nélküli nap: 0. Mindkét szabály ugyanabból a körből választ: legalább 2 milliárd dolláros cégérték, a fundamentális rang felső 30%-a, legalább 5M USD napi forgalom, nem SPAC. Vétel a következő nyitón, kilépés bruttó +10%-nál vagy 6 naptári hónap után, stop nélkül. Díj 0,45%, legalább 7 USD oldalanként, 2000 USD ügyletenként. Hetente legfeljebb három jelzés, már tartott papír nem kap újat.

A paramétert minden évre az addig lezárult ügyletek választják: a heti 2–3 jelzést adó változatok közül a legjobb találati arányú.

**Következtetés** (kézzel írt, a 2026-12-25-i futás alapján)

1. **Egyik szabály sem javít.** A visszahúzódás 69,8%-ban, a kitörés 70,7%-ban érte el a célárat. Egy hasonló volatilitású cég véletlen választása ugyanazokon a napokon 71,7%-ot és 70,3%-ot adott.
2. **A visszahúzódás a fundamentális rangnál rosszabb** (69,8% a 74,3% ellen, a különbség hibahatáron túli). A kitörésnél a különbség a hibahatáron belül van.
3. **A magasabb találati arányt a volatilitás és az ijedt piac adja, nem a belépési minta.** A szűkebb változatok 80% fölötti aránya mellett a hasonló volatilitású kontroll is magas.
4. **Egy céget tartva túl sok a bukás:** 35 ügyletből 10, illetve 43-ból 11 nem érte el a célárat.
5. **Egyik szabályt sem javaslom bevezetni.** A heti 2–3 jelzés teljesíthető, de a jobb találati arány nem.

## Eredmény

| Szabály | Választás | Jelzés | Heti átlag | 2–3 jelzéses hét | Üres hét | Leghosszabb szünet (hét) | Célárat elérte | Nettó várható érték | Bruttó −40%-nál nagyobb veszteség | Max. visszaesés |
|---|---|---|---|---|---|---|---|---|---|---|
| Visszahúzódás | a szabály | 1611 | 2,96 | 98,9% | 4 | 2 | 69,8% | +1,9% | 28 | -12,3% |
| Visszahúzódás | kontroll: fundamentális rang | 1611 | 2,96 | 98,9% | 4 | 2 | 74,3% | +2,8% | 20 | -12,8% |
| Visszahúzódás | kontroll: hasonló volatilitású cég | 1611 | 2,96 | 98,9% | 4 | 2 | 71,7% | +2,4% | 26 | – |
| Kitörés | a szabály | 1429 | 2,62 | 87,0% | 30 | 3 | 70,7% | +2,1% | 27 | -9,9% |
| Kitörés | kontroll: fundamentális rang | 1429 | 2,62 | 87,0% | 30 | 3 | 71,7% | +2,2% | 24 | -11,0% |
| Kitörés | kontroll: hasonló volatilitású cég | 1429 | 2,62 | 87,0% | 30 | 3 | 70,3% | +1,7% | 29 | – |

A „hasonló volatilitású cég” kontroll az aznapi jogosultak közül a tíz legközelebbi volatilitású cég átlaga, vagyis egy véletlen választás várható eredménye. A visszaesés 100 helyes, mindig teljesen feltöltött számlára vonatkozik, ezért csak egymás közt hasonlítható.

## Javulás a #77 feltételei szerint

Az időszakot más vizsgálatok is használták, ezért a mérés kedvező eredménynél sem állíthatna igazolt javulást (`held_out=False`).

| Szabály | Kontroll | Találati különbség (százalékpont, 95%) | Nettó különbség (százalékpont) | Javulás |
|---|---|---|---|---|
| Visszahúzódás | fundamentális rang | -4,5 (-7,4 – -1,6) | -0,9 | nem |
| Visszahúzódás | hasonló volatilitású cég | -1,9 (-4,0 – +0,3) | -0,6 | nem |
| Kitörés | fundamentális rang | -1,0 (-4,4 – +2,4) | -0,2 | nem |
| Kitörés | hasonló volatilitású cég | +0,5 (-2,5 – +3,6) | +0,3 | nem |

## Évenként

| Szabály | Év és választott változat | Ügylet | Célárat elérte | Véletlen kontroll | Nettó átlag | Véletlen kontroll |
|---|---|---|---|---|---|---|
| Visszahúzódás | 2016 · visszaesés ≥ 5% | 141 | 64,5% | 71,5% | +2,8% | +4,3% |
| Visszahúzódás | 2017 · visszaesés ≥ 5% | 156 | 69,9% | 76,3% | +3,5% | +4,6% |
| Visszahúzódás | 2018 · visszaesés ≥ 5% | 159 | 56,0% | 63,9% | -1,1% | +0,6% |
| Visszahúzódás | 2019 · visszaesés ≥ 5% | 152 | 76,3% | 73,1% | +3,3% | +2,4% |
| Visszahúzódás | 2020 · visszaesés ≥ 5% | 156 | 81,4% | 84,7% | +4,8% | +5,7% |
| Visszahúzódás | 2021 · visszaesés ≥ 5% | 156 | 66,7% | 66,6% | -1,2% | -0,1% |
| Visszahúzódás | 2022 · visszaesés ≥ 5% | 155 | 63,2% | 62,5% | -0,0% | -0,4% |
| Visszahúzódás | 2023 · visszaesés ≥ 5% | 156 | 67,9% | 70,8% | +1,9% | +3,0% |
| Visszahúzódás | 2024 · visszaesés ≥ 5% | 159 | 71,1% | 70,4% | +2,2% | +2,2% |
| Visszahúzódás | 2025 · visszaesés ≥ 10% | 152 | 73,7% | 72,4% | +1,1% | +1,5% |
| Visszahúzódás | 2026 · visszaesés ≥ 10% | 69 | 87,0% | 83,5% | +5,6% | +4,4% |
| Kitörés | 2016 · 126 napos csúcs, forgalom ≥ 1,5× | 117 | 69,2% | 71,2% | +4,3% | +3,9% |
| Kitörés | 2017 · 126 napos csúcs, forgalom ≥ 1,5× | 139 | 77,0% | 72,4% | +5,4% | +4,1% |
| Kitörés | 2018 · 126 napos csúcs, forgalom ≥ 1,5× | 124 | 55,6% | 61,5% | -2,5% | -0,1% |
| Kitörés | 2019 · 63 napos csúcs, forgalom ≥ 1,5× | 136 | 74,3% | 73,0% | +3,5% | +2,5% |
| Kitörés | 2020 · 63 napos csúcs, forgalom ≥ 1,5× | 140 | 79,3% | 82,8% | +4,8% | +5,1% |
| Kitörés | 2021 · 63 napos csúcs, forgalom ≥ 1,5× | 155 | 66,5% | 66,3% | -1,0% | -1,0% |
| Kitörés | 2022 · 63 napos csúcs, forgalom ≥ 1,5× | 110 | 55,5% | 60,5% | -3,8% | -2,1% |
| Kitörés | 2023 · 63 napos csúcs, forgalom ≥ 1,5× | 141 | 73,8% | 73,4% | +4,1% | +2,8% |
| Kitörés | 2024 · 63 napos csúcs, forgalom ≥ 1,5× | 150 | 68,0% | 68,7% | +1,1% | +1,2% |
| Kitörés | 2025 · 63 napos csúcs, forgalom ≥ 1,5× | 147 | 76,9% | 66,5% | +2,3% | +0,1% |
| Kitörés | 2026 · 63 napos csúcs, forgalom ≥ 1,5× | 70 | 84,3% | 78,6% | +4,8% | +2,5% |

## Piaci időszakonként

| Szabály | Időszak | Ügylet | Célárat elérte | Véletlen kontroll | Nettó átlag | Véletlen kontroll |
|---|---|---|---|---|---|---|
| Visszahúzódás | VIX ≥ 24,5 | 267 | 85,0% | 81,4% | +6,1% | +4,9% |
| Visszahúzódás | VIX < 24,5 | 1344 | 66,8% | 69,8% | +1,0% | +1,9% |
| Visszahúzódás | S&P 500 a 200 napos átlag fölött | 1315 | 68,8% | 70,6% | +1,5% | +2,1% |
| Visszahúzódás | S&P 500 a 200 napos átlag alatt | 296 | 74,3% | 76,6% | +3,6% | +3,8% |
| Kitörés | VIX ≥ 24,5 | 181 | 75,1% | 79,7% | +2,7% | +4,1% |
| Kitörés | VIX < 24,5 | 1248 | 70,1% | 68,9% | +2,0% | +1,4% |
| Kitörés | S&P 500 a 200 napos átlag fölött | 1236 | 71,0% | 69,5% | +2,3% | +1,6% |
| Kitörés | S&P 500 a 200 napos átlag alatt | 193 | 68,9% | 74,8% | +0,7% | +2,7% |

## Egyszerre egy cég

A nap legmagasabb pontszámú jelzése, amikor szabad a pénz.

| Szabály | Ügylet | Célárat nem érte el | Nettó átlag | Legrosszabb |
|---|---|---|---|---|
| Visszahúzódás | 35 | 10 | +4,0% | -23,7% |
| Kitörés | 43 | 11 | +3,9% | -58,0% |

## Minden kipróbált változat

Utólagos táblázat ugyanarra a tesztidőszakra. Innen választani tilos, mert az már a teszt eredményét használná.

| Szabály | Változat | Heti átlag | Célárat elérte | Véletlen kontroll | Különbség (százalékpont) | Nettó átlag | Véletlen kontroll |
|---|---|---|---|---|---|---|---|
| Visszahúzódás | visszaesés ≥ 5% | 2,96 | 70,1% | 71,0% | -1,0 | +1,9% | +2,3% |
| Visszahúzódás | visszaesés ≥ 5%, volatilitás ≥ 40% | 2,15 | 77,6% | 77,0% | +0,6 | +1,4% | +1,3% |
| Visszahúzódás | visszaesés ≥ 5%, volatilitás ≥ 60% | 0,96 | 83,7% | 83,4% | +0,4 | +2,4% | +3,0% |
| Visszahúzódás | visszaesés ≥ 10% | 2,43 | 74,4% | 74,4% | -0,1 | +1,9% | +2,2% |
| Visszahúzódás | visszaesés ≥ 10%, volatilitás ≥ 40% | 1,72 | 78,5% | 78,2% | +0,2 | +1,6% | +1,7% |
| Visszahúzódás | visszaesés ≥ 10%, volatilitás ≥ 60% | 0,74 | 84,2% | 84,7% | -0,5 | +2,5% | +3,4% |
| Visszahúzódás | visszaesés ≥ 15% | 1,35 | 78,0% | 77,5% | +0,6 | +1,8% | +2,1% |
| Visszahúzódás | visszaesés ≥ 15%, volatilitás ≥ 40% | 1,10 | 80,3% | 80,1% | +0,2 | +1,8% | +2,2% |
| Visszahúzódás | visszaesés ≥ 15%, volatilitás ≥ 60% | 0,54 | 83,2% | 85,8% | -2,6 | +2,0% | +3,7% |
| Kitörés | 63 napos csúcs, forgalom ≥ 1,5× | 2,66 | 71,0% | 70,3% | +0,8 | +2,1% | +1,8% |
| Kitörés | 63 napos csúcs, forgalom ≥ 1,5×, volatilitás ≥ 40% | 1,39 | 76,6% | 76,0% | +0,6 | +1,2% | +1,2% |
| Kitörés | 63 napos csúcs, forgalom ≥ 1,5×, volatilitás ≥ 60% | 0,52 | 84,7% | 83,2% | +1,5 | +3,3% | +3,0% |
| Kitörés | 63 napos csúcs, forgalom ≥ 2× | 2,27 | 69,7% | 70,4% | -0,8 | +1,4% | +1,7% |
| Kitörés | 63 napos csúcs, forgalom ≥ 2×, volatilitás ≥ 40% | 1,05 | 76,0% | 76,1% | -0,1 | +1,4% | +1,3% |
| Kitörés | 63 napos csúcs, forgalom ≥ 2×, volatilitás ≥ 60% | 0,34 | 83,0% | 83,7% | -0,7 | +3,5% | +3,2% |
| Kitörés | 63 napos csúcs, forgalom ≥ 3× | 1,55 | 70,9% | 70,7% | +0,3 | +1,5% | +1,6% |
| Kitörés | 63 napos csúcs, forgalom ≥ 3×, volatilitás ≥ 40% | 0,65 | 74,7% | 76,8% | -2,1 | +0,9% | +1,6% |
| Kitörés | 63 napos csúcs, forgalom ≥ 3×, volatilitás ≥ 60% | 0,20 | 82,0% | 83,8% | -1,8 | +3,4% | +3,7% |
| Kitörés | 126 napos csúcs, forgalom ≥ 1,5× | 2,52 | 69,0% | 70,2% | -1,3 | +1,7% | +1,8% |
| Kitörés | 126 napos csúcs, forgalom ≥ 1,5×, volatilitás ≥ 40% | 1,20 | 75,8% | 76,5% | -0,7 | +1,1% | +1,3% |
| Kitörés | 126 napos csúcs, forgalom ≥ 1,5×, volatilitás ≥ 60% | 0,43 | 84,7% | 84,2% | +0,5 | +3,1% | +3,5% |
| Kitörés | 126 napos csúcs, forgalom ≥ 2× | 2,09 | 68,4% | 70,6% | -2,1 | +1,3% | +1,9% |
| Kitörés | 126 napos csúcs, forgalom ≥ 2×, volatilitás ≥ 40% | 0,89 | 75,8% | 76,3% | -0,5 | +1,5% | +1,4% |
| Kitörés | 126 napos csúcs, forgalom ≥ 2×, volatilitás ≥ 60% | 0,28 | 83,8% | 84,4% | -0,6 | +3,6% | +3,7% |
| Kitörés | 126 napos csúcs, forgalom ≥ 3× | 1,36 | 71,0% | 70,4% | +0,6 | +1,5% | +1,7% |
| Kitörés | 126 napos csúcs, forgalom ≥ 3×, volatilitás ≥ 40% | 0,54 | 76,4% | 77,2% | -0,8 | +1,4% | +1,6% |
| Kitörés | 126 napos csúcs, forgalom ≥ 3×, volatilitás ≥ 60% | 0,17 | 81,3% | 84,6% | -3,3 | +2,9% | +4,0% |
| Kitörés | 252 napos csúcs, forgalom ≥ 1,5× | 2,33 | 69,5% | 69,8% | -0,3 | +1,7% | +1,7% |
| Kitörés | 252 napos csúcs, forgalom ≥ 1,5×, volatilitás ≥ 40% | 1,03 | 77,3% | 76,2% | +1,2 | +1,4% | +1,3% |
| Kitörés | 252 napos csúcs, forgalom ≥ 1,5×, volatilitás ≥ 60% | 0,36 | 85,3% | 84,6% | +0,7 | +3,2% | +3,7% |
| Kitörés | 252 napos csúcs, forgalom ≥ 2× | 1,88 | 69,1% | 70,4% | -1,3 | +1,5% | +1,9% |
| Kitörés | 252 napos csúcs, forgalom ≥ 2×, volatilitás ≥ 40% | 0,71 | 78,8% | 76,0% | +2,8 | +1,9% | +1,3% |
| Kitörés | 252 napos csúcs, forgalom ≥ 2×, volatilitás ≥ 60% | 0,23 | 84,4% | 84,5% | -0,1 | +3,8% | +3,8% |
| Kitörés | 252 napos csúcs, forgalom ≥ 3× | 1,19 | 73,0% | 70,3% | +2,7 | +2,1% | +1,7% |
| Kitörés | 252 napos csúcs, forgalom ≥ 3×, volatilitás ≥ 40% | 0,42 | 78,9% | 76,7% | +2,3 | +1,6% | +1,5% |
| Kitörés | 252 napos csúcs, forgalom ≥ 3×, volatilitás ≥ 60% | 0,13 | 81,7% | 84,5% | -2,8 | +2,9% | +4,1% |

## Példa a jelzés formájára

Lezárt múltbeli jelzések, nem ajánlás.

| Nap | Részvény | Pontszám | Indoklás |
|---|---|---|---|
| 2026-06-08 | SSRM | 1,24 | Emelkedő trendben visszahúzódott: a záróár 25,5%-kal van a 20 napos csúcs alatt, de 4,5%-kal a 200 napos átlag fölött. |
| 2026-06-09 | BPOP | 1,69 | Kitörés: a záróár magasabb az előző 63 tőzsdenap minden záróáránál, a forgalom a szokásos 1,7-szerese. |

## Korlátok

- A minta ma is jegyzett NASDAQ-cégekből áll (#31), ezért a találati arányok szépítettek. Ez a kontrollokra is igaz.
- A tesztidőszakot a projekt más vizsgálatai már használták. Kedvező eredmény sem lett volna érintetlen próba.
- A #44 mintájához és a 2026-12-18 utáni döntésekhez a mérés nem nyúl. A fagyasztott szabály változatlan.
