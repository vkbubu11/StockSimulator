# A végső próba terve (#12)

Ezt a tervet és a kódját **az új adatok eredményének megnézése előtt** rögzítjük. A git-előzmény igazolja a sorrendet. A próbát egyszer futtatjuk; ha programhiba miatt ismételni kell, az ok a riportba kerül. Az eredményt akkor is közöljük, ha kedvezőtlen.

## Miért kell új adat?

A NASDAQ-cégek 2013–2026-os eredményeit a fejlesztés közben láttuk, és a 3 éves szűrőt a bukók ismeretében választottuk. Ezek az adatok ezért nem alkalmasak független próbára. Két minta maradt, amelyen a szabályt soha nem mértük:

| Minta | Mi ez? | Miért érintetlen? |
|---|---|---|
| **A – NYSE** | a New York-i tőzsdén ma jegyzett törzsrészvények | a program és minden eddigi kutatás csak NASDAQ-cégekkel dolgozott |
| **B – kimaradt NASDAQ** | 34 NASDAQ-cég (pl. UAL, UTHR, BHF) | a névszűrő a „Unit” és a „Right” szórészlet miatt tévesen kidobta őket (United, Community, Bright…) |

**Amit ezek nem tudnak:** ugyanazokra a piaci válságokra vonatkoznak, mint a fejlesztés. A cégek újak, a válságok nem. A NYSE-cégek egy része az S&P 500-on át szerepelt a program esélybecslésének kalibrálásában, de a vizsgált szabály azt nem használja. A csődbe ment cégek itt is hiányoznak.

## A befagyasztott szabály

`validation/holdout.py`, `FROZEN`; az azonosítóját teszt rögzíti. Jeles nap (VIX ≥ 24,5), volatilitás ≥ 80%, 20 napos medián forgalom ≥ 1M USD, ár ≥ 1 USD, cégérték ≥ 2 mrd USD, fundamentális pontszám a felső 30%-ban, az ár nem magasabb, mint 756 kereskedési nappal korábban, SPAC-ok nélkül. Vétel másnap nyitón 2000 USD-ért, célár nettó +10%, határidő 6 naptári hónap. Sorrend: pontszám, majd ticker.

- **Pontszám:** ugyanaz a 8 jel és havi eljárás (`fundamental_study.panel`). Az A mintában a rangsor a NYSE-cégek között készül, a B mintában a teljes NASDAQ-kör és a 34 cég között.
- **Időszak:** 2013-tól minden olyan jeles nap, amelynek az ablaka a letöltött adatok végéig és `HOLDOUT_START` előtt lezárult.
- **Összehasonlító csoport (eredeti szűrő):** ugyanezek a feltételek a 3 éves szabály nélkül. „Többi” = az eredeti szűrőn átmegy, a 3 évesen nem.

## Elsődleges kérdések, az A mintán

1. **Működik-e a 3 éves szűrő?** Igen, ha a sikertelen arány különbségének (szűrő mínusz többi) epizódonkénti 95%-os intervalluma teljesen nulla alatt van.
2. **Teljesül-e a 90%-os cél?** Igen, ha mindkettő igaz:
   - az esetek célárelérésének epizódonkénti 95%-os intervalluma 90% felett kezdődik, **és**
   - egyszerre egy céggel az ügyletek célárelérésének egyoldali 95%-os Clopper–Pearson alsó korlátja legalább 90% (bukó nélkül ehhez 29 ügylet kell).

**Kevés adat:** 30-nál kevesebb szűrt eset vagy 5-nél kevesebb epizód esetén a válasz „nem dönthető el”, bármilyen szép az arány.

## Másodlagos eredmények

A B minta ugyanezekkel a számokkal, ítélet nélkül. Mindkét mintára: lefedettség, −10 / −15 / −20% előbb, a nettó eredmény és a közbenső esés eloszlása, 2020 nélküli számok, a számla legnagyobb visszaesése (`portfolio.engine`), és a piaci referencia: az SPY hozama ugyanazokban az ablakokban.

## Stresszteszt

Az A minta szűrt esetein, egyenként: 0,5% csúszás vételkor és lejáratkor; kétszeres díj; 1%-os teljesülési tolerancia; egy nappal későbbi belépés; 2020 nélkül. Továbbá: hány százaléknyi hiányzó, −100%-os csődös eset vinné 90% alá a célárelérést, és nulla alá az átlagos nettó eredményt.

## Sorrend

1. A terv, a kód és a tesztek commitja, a Codex ellenőrzése.
2. Próbafutás a már ismert NASDAQ-mintán: a kódnak a korábbi eredményt kell visszaadnia.
3. Az A és B minta letöltése. A letöltő csak darabszámokat ír ki, kimenetet nem.
4. A Codex jóváhagyása után egyetlen futás, majd a `reports/validation.md`.
5. A hiányzó 34 cég felvétele a programba, külön PR-ben.
