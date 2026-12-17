# Független ellenőrzés

Készíti: `python research/holdout_data.py`, majd `python research/holdout_run.py`. A terv, amelyet az eredmények előtt rögzítettünk: [docs/holdout_protocol.md](../docs/holdout_protocol.md). A szabály azonosítója: `29253c62bf2a`.

\* Az esetek aránya, amelyek a küszöböt a célár előtt érték el.

## Következtetés

Kézzel írt rész, az egyetlen futás után (2026-12-17, kód: 861cdd9, a Codex jóváhagyásával). Az alatta lévő táblák a futás változatlan kimenete.

**A próba nem igazolta a szabályt.** Mindkét elsődleges kérdésre „nem” a válasz:

1. **A 3 éves szűrő előnye a NYSE-cégeken nem bizonyított.** A bukók aránya ott is kisebb volt (2,0% az 5,9% helyett), de a hibahatár átlóg a nullán (−11,1 – +3,9 pont). 2020 nélkül alig van különbség (93,1% és 91,6% célárelérés).
2. **A 90%-os cél nem igazolt.** Egyszerre egy céggel 14 ügyletből 2 bukott (HRB 2020-ban −1,3%, KSS 2022-ben **−57,7%**). Ez 86%-os célárelérés, az alsó korlát 61,5%.
3. **Egyszerre egy céggel a szabály nem vert rá a piacra.** Az átlagos nettó eredmény ügyletenként 4,4% volt, az SPY-é ugyanazokban az ablakokban 4,6%. Egyetlen nagy bukó több ügylet nyereségét elviszi.

**Ami megmaradt:** az eseteknek itt is 98,0%-a elérte a célt, a nagy és erős cégek jeles napokon a NYSE-n is többnyire visszapattantak, és a stresszteszt egyik feltétele sem rontotta ezt 97,6% alá. A legtöbb eset viszont 2020-ból származik.

A NASDAQ-os 0 / 19 tehát részben utólagos kiválasztás eredménye. Ettől a ponttól a NYSE-minta sem érintetlen: ha a szabályt ezután módosítjuk, ezeken a cégeken már nem lehet függetlenül ellenőrizni. Független próba csak a `HOLDOUT_START` utáni döntésekből jöhet.

## A minta – NYSE (elsődleges)

430 jeles nap; a szűrt cégek 213 napon adtak vételt (49,5%). Ismeretlen kimenet: 0, ebből a befagyasztott szabálynál 0. Az ítéletben ezek a szabály ellen számítanak (nála bukó, a többinél siker), és a határidőig lekötik a pénzt; az alábbi esettáblában nem szerepelnek.

**Működik-e a 3 éves szűrő?** nem. **Teljesül-e a 90%-os cél?** nem, ha az egymás utáni ügyletek függetlenek; e feltevés nélkül, epizódszinten: nem.

Bukós epizód a befagyasztott szabálynál: 4 / 13; a bukós epizódok arányának egzakt, egyoldali 95%-os felső korlátja 57,3%. Ugyanazon válság esetei és ügyletei összefüggnek, ezért bukó nélkül a bootstrap 100–100%-os határa önmagában nem bizonyíték.

| Csoport | Eset | Cég | Epizód | Elérte a célt | 95%-os határ | −10 / −15 / −20% előbb* | Átlagos nettó | SPY ugyanakkor |
|---|---|---|---|---|---|---|---|---|
| befagyasztott szabály | 2 646 | 104 | 13 | 98,0% | 86,8% – 98,9% | 40,0% / 23,7% / 13,8% | 9,6% | 5,2% |
| eredeti szűrő (3 éves szabály nélkül) | 7 222 | 202 | 13 | 95,5% | 83,9% – 96,6% | 37,1% / 19,9% / 10,1% | 9,3% | 6,1% |
| többi | 4 576 | 159 | 9 | 94,1% | 81,4% – 96,8% | 35,5% / 17,7% / 8,0% | 9,1% | 6,7% |
| befagyasztott szabály, 2020 nélkül | 131 | 12 | 11 | 93,1% | 84,1% – 100,0% | 34,4% / 20,6% / 14,5% | 6,2% | 5,4% |
| többi, 2020 nélkül | 357 | 24 | 8 | 91,6% | 74,6% – 98,3% | 37,0% / 27,2% / 21,3% | 7,9% | 3,6% |

A sikertelen arány különbsége (szabály mínusz többi): **-3,9 pont (-11,1 – +3,9)**.

Eloszlás a befagyasztott szabálynál, legrosszabb / 5% / 25% / medián: nettó eredmény -57,7% / 10,0% / 10,0% / 10,0%; közbenső esés -68,4% / -30,0% / -14,6% / -7,4%.

**Egyszerre egy cég**

| Szabály | Ügylet | Bukó (az ismeretlennel együtt) | Célárelérés alsó korlátja | Átlagos nettó (ismert) | SPY ugyanakkor (ismert) | A számla legnagyobb visszaesése |
|---|---|---|---|---|---|---|
| befagyasztott szabály | 14 | 2 | 61,5% | 4,4% | 4,6% | 58,6% |
| eredeti szűrő | 20 | 3 | 65,6% | 2,5% | 3,9% | 62,1% |

Nem érte el a célt: AYI (2 eset, először 2020-06-05, nettó 3,7%); COP (1 eset, először 2020-06-15, nettó -5,3%); CVX (4 eset, először 2020-06-11, nettó -1,4%); EOG (10 eset, először 2020-06-02, nettó -5,4%); EPD (4 eset, először 2020-06-04, nettó 1,4%); HIW (8 eset, először 2020-06-03, nettó -3,8%); HRB (10 eset, először 2020-05-26, nettó -4,6%); KD (1 eset, először 2026-04-07, nettó -12,3%); KSS (8 eset, először 2022-01-25, nettó -49,8%); PDM (3 eset, először 2020-04-08, nettó -25,8%); QSR (2 eset, először 2020-05-26, nettó 5,7%); VYX (1 eset, először 2020-04-06, nettó 6,3%).

## Stresszteszt, befagyasztott szabály

| Feltétel | Elérte a célt | 95%-os határ | Átlagos nettó | Egyszerre egy cég: bukó / ügylet |
|---|---|---|---|---|
| alap | 98,0% | 86,8% – 98,9% | 9,6% | 2 / 14 |
| 0,5% csúszás vételkor és lejáratkor | 97,7% | 85,2% – 98,9% | 9,5% | 2 / 14 |
| kétszeres díj | 97,6% | 85,2% – 98,9% | 9,5% | 2 / 14 |
| 1%-os teljesülési tolerancia | 97,6% | 85,2% – 98,9% | 9,5% | 2 / 14 |
| egy nappal későbbi belépés | 97,8% | 87,6% – 100,0% | 9,6% | 2 / 13 |

**Hiányzó csődök:** ha az összes valódi eset 8,1%-a látatlan, teljes veszteséggel járó csőd lenne, a célárelérés 90,0% alá esne; 8,7% felett az átlagos nettó eredmény is negatív lenne.

## B minta – kimaradt NASDAQ-cégek (másodlagos)

430 jeles nap; a szűrt cégek 59 napon adtak vételt (13,7%). Ismeretlen kimenet: 0, ebből a befagyasztott szabálynál 0. Az ítéletben ezek a szabály ellen számítanak (nála bukó, a többinél siker), és a határidőig lekötik a pénzt; az alábbi esettáblában nem szerepelnek.

**Működik-e a 3 éves szűrő?** nem dönthető el. **Teljesül-e a 90%-os cél?** nem dönthető el, ha az egymás utáni ügyletek függetlenek; e feltevés nélkül, epizódszinten: nem dönthető el.

Bukós epizód a befagyasztott szabálynál: 0 / 2; a bukós epizódok arányának egzakt, egyoldali 95%-os felső korlátja 77,6%. Ugyanazon válság esetei és ügyletei összefüggnek, ezért bukó nélkül a bootstrap 100–100%-os határa önmagában nem bizonyíték.

| Csoport | Eset | Cég | Epizód | Elérte a célt | 95%-os határ | −10 / −15 / −20% előbb* | Átlagos nettó | SPY ugyanakkor |
|---|---|---|---|---|---|---|---|---|
| befagyasztott szabály | 59 | 2 | 2 | 100,0% | 100,0% – 100,0% | 52,5% / 44,1% / 39,0% | 10,0% | 6,3% |
| eredeti szűrő (3 éves szabály nélkül) | 105 | 2 | 2 | 96,2% | 95,7% – 100,0% | 41,9% / 36,2% / 30,5% | 9,5% | 6,5% |
| többi | 46 | 2 | 2 | 91,3% | 88,2% – 100,0% | 28,3% / 26,1% / 19,6% | 8,7% | 6,7% |
| befagyasztott szabály, 2020 nélkül | 0 | – | – | – | – | – | – | – |
| többi, 2020 nélkül | 12 | 1 | 1 | 100,0% | 100,0% – 100,0% | 0,0% / 0,0% / 0,0% | 10,0% | 3,9% |

A sikertelen arány különbsége (szabály mínusz többi): **-8,7 pont (-11,8 – -8,7)**.

Eloszlás a befagyasztott szabálynál, legrosszabb / 5% / 25% / medián: nettó eredmény 10,0% / 10,0% / 10,0% / 10,0%; közbenső esés -52,6% / -48,4% / -32,7% / -11,5%.

**Egyszerre egy cég**

| Szabály | Ügylet | Bukó (az ismeretlennel együtt) | Célárelérés alsó korlátja | Átlagos nettó (ismert) | SPY ugyanakkor (ismert) | A számla legnagyobb visszaesése |
|---|---|---|---|---|---|---|
| befagyasztott szabály | 3 | 0 | 36,8% | 10,0% | 11,6% | 45,7% |
| eredeti szűrő | 5 | 1 | 34,3% | 6,9% | 11,0% | 45,7% |

Nem érte el a célt: egy eset sem.
