# Történelmi részvénylista

A projekt gyökeréből futtasd a `python research/universe_cases.py` parancsot.
A `--data` kapcsolóval külön mappát választhatsz. A bemenetek a prices_9813,
prices_all, macro és fund_scores Parquet fájlok, továbbá a membership.csv.
A CSV minden sora egy állapotváltozás. Szintetikus példa

```csv
ticker,effective,known,state
ABC,2014-01-02,2014-01-03,member
ABC,2016-03-01,2016-03-04,bankrupt
```

Az effective a hatály napja, a known az első olyan kereskedési nap,
amelynek zárásakor az információ már ismert volt. Zárás utáni közzétételnél
a következő kereskedési napot használd. A fund_scores.date ugyanezt a
rendelkezésre állási időt jelöli. A macro index legyen teljes kereskedési naptár.
A member a vizsgált univerzum tagja, az excluded a kizárt papír (például SPAC).
A delisted és bankrupt lezárja a megfigyelést. A tényleges kivezetési hozam
külön adatot igényel. A ticker újrafelhasználását az import előtt oldd fel.

A universe_audit.parquet az összes vizsgált jelöltet tartalmazza. Az eligible
jelzi a tagságot. A mintavétel a régi kutatás szerinti VIX-jeles napokat
és minden ötödik napot tartalmazza. Az f10 az első bruttó +10%-os teljesülés
napja a 0,25%-os toleranciával. A 999 teljes 252 nap alatti elmaradást jelöl,
a hiányzó érték rövidebb megfigyelést. Ha sessions_observed legalább 126,
akkor a hiányzó f10 mellett is kizárható a 126 napon belüli találat.
Hiányzó gyertya után nincs automatikus átlépés a következő ismert nyitóra.

A universe_report.json számszerűsíti a lefedettséget. A universe_cases.parquet
csak a legalább 126 napig követhető tagokat adja át a régi kutatásoknak.
Ez a részhalmaz önmagában túlélési torzítást hordozhat. Értékeléshez az
audit táblán külön közöld a hiányos és ismeretlen kimeneteket.

Tagsági adatok nélkül a `python research/universe_cases.py --price-proxy`
csak diagnosztikai futás. A proxy_ előtagú fájlokban a tagság ismeretlen,
a mai részvénylista nem helyettesíti a korábbit. A forrásból teljesen hiányzó
árfolyamokat a kód nem tudja rekonstruálni.
