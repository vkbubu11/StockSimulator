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
a hiányzó érték bizonytalan vagy rövidebb megfigyelést. A belépés nem
tolódhat el. A belső adathiány (gap_126) nem érintés és nem hosszabbítja
az időszakot. A következő ismert napon a megfigyelés folytatódik.
A korábbi ismert záróhoz képest 900% feletti emelkedés napjától
a kimenet ismeretlen, a korábbi találat megmarad. A price_break az első
126 napot jelöli, a followup a 252 napot. A sessions_observed a ténylegesen
megfigyelt napok száma. A naptár végét a többségi záróár-lefedettség adja.

**Arányt csak érett esetekből számolj**, a korai nyertesekre is vonatkozik
a mature_126 feltétel. A 126 napos találat f10 <= 126. Ha nincs találat
és e126 is hiányzik, külön vizsgáld a kivezetést és az ismeretlen eseteket.
A teljes piaci ablak elteltével is hiányozhat egy papír kimenete.

A universe_report.json számszerűsíti a lefedettséget. A universe_cases.parquet
csak a 126. napon érvényes záróárral rendelkező tagokat adja át a régi kutatásoknak.
Ez a részhalmaz önmagában túlélési torzítást hordozhat. Értékeléshez az
audit táblán külön közöld a hiányos és ismeretlen kimeneteket.

Tagsági adatok nélkül a `python research/universe_cases.py --price-proxy`
csak diagnosztikai futás. A proxy_ előtagú fájlokban a tagság ismeretlen,
a mai részvénylista nem helyettesíti a korábbit. A forrásból teljesen hiányzó
árfolyamokat a kód nem tudja rekonstruálni.

### Napi lefedettségi audit

Lehetséges referencia a [CRSP US Stock Database](https://www.crsp.org/) saját
licenccel, a szerződés szerinti helyi használatra. Nyers exportot ne ossz meg.
A 1998-06-01 óta vizsgált időszak végét, a forrás kiadását, a piaci naptárt és
a kivonat szűrőit rögzítsd helyben. A NYSE és NASDAQ törzsrészvények érvényes
név- és tőzsdetörténetét (PERMNO, adott napi ticker, tőzsde) bontsd kereskedési
napokra. A kivezetés az utolsó tagsági sorra kerüljön. A tagsági intervallumokból
indulj, hogy az árfolyam nélküliek is a nevezőben maradjanak.

A helyi CSV formátuma dátum szerint rendezve, szintetikus példával

```csv
date,id,ticker,exchange,matched,event,payout
2010-01-04,1,ABC,NYSE,0,bankrupt,unknown
2010-04-01,2,ABC,NYSE,1,,
```

A matched értéke csak akkor 1, ha a helyi árfolyamhoz az aznapi azonosító
egyértelműen kapcsolható és a záróár pozitív, véges. A ticker önmagában kevés.
A névváltozás megtartja az id-t, új kibocsátás külön id-t kap. A delisted
és bankrupt végleges kivezetés, a known igazolt nulla kifizetés is lehet.
A hiányzó kifizetés ismeretlen. Ezek utólagos auditadatok, döntésre a
membership.csv known mezőjét használd.

`python -m data_pipeline.coverage data/panel.csv` a bemenet SHA-256 lenyomatát
és az egyező papírnapok arányát adja évenként és tőzsdénként. A kimaradó
csoportokat külön egyeztesd a forrással. A full_validation mindig hamis,
mert az egyezés önmagában a referencia teljességét nem bizonyítja.
