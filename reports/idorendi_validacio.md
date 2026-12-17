# Időrendi validáció: a fő mérés hibahatárokkal

Készíti: `python research/validation_report.py`. Definíciók: [docs/metrics.md](../docs/metrics.md). Nettó +10%, 6 naptári hónap, VIX-jeles napok, volatilitás ≥ 80%, csak érett esetek.

**Sikertelen arány.** A 95%-os hibahatár egész piaci epizódok újramintázásából jön. „Bukós cég” és „bukós epizód”: amelyben legalább egy eset sikertelen volt; mellettük az egyoldali 95%-os felső korlát.

| Minta | Csoport | Eset | Cég | Epizód | Sikertelen | 95%-os határ | Bukós cég (felső korlát) | Bukós epizód (felső korlát) |
|---|---|---|---|---|---|---|---|---|
| 1998–2012, csak ár alapján* | 3 éves szűrő | 10 183 | 142 | 13 | 8,9% | 7,2% – 16,2% | 70 (56,5%) | 7 (77,6%) |
| 1998–2012, csak ár alapján* | többi | 14 069 | 190 | 18 | 12,8% | 9,2% – 15,4% | 133 (75,5%) | 15 (95,3%) |
| 2013–2026 | 3 éves szűrő | 1 230 | 58 | 10 | 0,5% | 0,0% – 0,7% | 3 (12,8%) | 2 (50,7%) |
| 2013–2026 | többi | 4 080 | 132 | 18 | 7,5% | 4,0% – 10,9% | 35 (33,6%) | 11 (80,1%) |
| 2013–2026, 2020 nélkül | 3 éves szűrő | 190 | 18 | 8 | 0,5% | 0,0% – 0,9% | 1 (23,8%) | 1 (47,1%) |
| 2013–2026, 2020 nélkül | többi | 1 073 | 54 | 16 | 8,5% | 3,6% – 13,9% | 15 (39,5%) | 9 (77,3%) |
| 2013–2020 | 3 éves szűrő | 1 040 | 43 | 3 | 0,5% | 0,0% – 0,5% | 2 (13,9%) | 1 (86,5%) |
| 2013–2020 | többi | 3 025 | 91 | 5 | 7,1% | 0,0% – 7,6% | 20 (30,3%) | 2 (81,1%) |
| 2013–2020, 2020 nélkül | 3 éves szűrő | 0 | – | – | – | – | – | – |
| 2013–2020, 2020 nélkül | többi | 18 | 2 | 2 | 0,0% | 0,0% – 0,0% | 0 (77,6%) | 0 (77,6%) |
| 2021–2026 | 3 éves szűrő | 190 | 18 | 8 | 0,5% | 0,0% – 0,9% | 1 (23,8%) | 1 (47,1%) |
| 2021–2026 | többi | 1 055 | 53 | 14 | 8,6% | 3,6% – 14,4% | 15 (40,2%) | 9 (84,7%) |

**A szűrő előnye** (szűrő mínusz többi, százalékpont, azonos epizódokon újramintázva; negatív = kevesebb bukó)

| Minta | Különbség | 95%-os határ |
|---|---|---|
| 1998–2012, csak ár alapján* | -3,9 | -6,8 – +4,1 |
| 2013–2026 | -7,0 | -10,3 – -3,9 |
| 2013–2026, 2020 nélkül | -8,0 | -13,7 – -3,6 |
| 2013–2020 | -6,7 | -7,1 – +0,0 |
| 2021–2026 | -8,1 | -14,0 – -3,6 |

\* 1998–2012-ben nincs fundamentális adat: a „nagy és erős” szűrő helyett napi 20 millió dolláros forgalom a feltétel. Az epizódok egybeolvadnak a hosszú válságokban.

## Egyszerre egy cég

A lista első cége minden jeles napon, amikor szabad a pénz (2013–2026). A felső korlát az ügyleteket függetlennek veszi, ezért inkább kedvező.

| Csoport | Ügylet | Sikertelen | 95%-os felső korlát | Átlagos nettó eredmény | 2020 nélkül |
|---|---|---|---|---|---|
| 3 éves szűrő | 19 | 0 | 14,6% | 10,0% | 0 / 14 |
| teljes nagy és erős lista | 26 | 4 | 31,8% | 3,8% | 4 / 21 |

**Kihagyott esetek**

| Ok | 1998–2012 | 2013–2026 |
|---|---|---|
| még nem érett | 0 | 157 |
| hiányzó belépési nap | 0 | 0 |
| hibás árugrás | 0 | 0 |
| összes vizsgált eset | 24 252 | 5 467 |

## Amit ez nem bizonyít

- **Nincs érintetlen múltbeli adat.** A 3 éves szűrőt a 2013–2026-os bukók átnézése után választottuk, az ott mért előny ezért szépített. Az 1998–2012-es minta azonos irányú, de a hibahatára átlóg a nullán, tehát önmagában nem igazolja. Igazán független próba csak a 2026. december 18. utáni döntésekből jöhet (`HOLDOUT_START`).
- Csak ma is jegyzett cégek szerepelnek; a csődbe mentek hiánya szépít.
- A felső korlátok mutatják, mekkora bukási arányt nem lehet kizárni. Ezek nem előrejelzések.
