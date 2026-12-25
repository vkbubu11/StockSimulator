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

Csak ingyenes adatokat használunk. A [Nasdaq Trader szimbólumlistáiból](https://www.nasdaqtrader.com/trader.aspx?id=symboldirdefs)
(nasdaqlisted.txt és otherlisted.txt) a felhasználási feltételek szerint
naponta ments helyi, dátumozott pillanatképet. Szűrd ki a tesztpapírokat
és ETF-eket, ellenőrizd a tőzsdét és a törzsrészvény besorolást.
A [SEC tickerlistája](https://www.sec.gov/files/company_tickers.json)
a kibocsátó CIK-jét adja. Egy CIK-hez több részvényosztály tartozhat,
ezért az id a CIK, a stabil részvényosztály-azonosító és a kibocsátási
sorozat együttese legyen. Azonos ticker másik CIK-kel új id-t kap.
A bizonytalan megfeleltetés maradjon matched=0.

Az [EDGAR keresőben](https://www.sec.gov/edgar/search/) ellenőrizd a
Form 25 és 25-NSE kivezetési bejelentéseket és a 8-K 1.03 csődeseményeket.
A csődbejelentés önmagában nem bizonyít kivezetést vagy nulla kifizetést.
A hatály és a közzététel napját külön rögzítsd. Tartsd be a
[SEC hozzáférési szabályait](https://www.sec.gov/developer).
A mai listával ne tölts vissza korábbi éveket. Az 1998-06-01-től vizsgált
időszakból csak a dokumentált napokat értékeld. Naplózd a hiányzó
időszakokat, a letöltési időket, forrásverziókat és szűrőket.
A fizetős CRSP csak a felhasználó külön döntésével jöhet szóba.

A tagsági napokból indulj, hogy az árfolyam nélküliek is a nevezőben maradjanak.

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

### Fejlesztési tanítóminta (#33)

A projekt gyökeréből, a helyi data mappával futtasd az alábbi parancsokat.
Új kimeneti mappát adj meg, a program nem ír felül meglévő mintát.

```sh
python research/universe_cases.py --price-proxy
python -m data_pipeline.training data data/training-v1
```

A manifest.json verziót, bemeneti és kimeneti SHA-256 lenyomatokat, sémát,
stratégiát és sorszámot tartalmaz. A két Parquet közös kulcsa (day, ticker).
Csak a features.parquet rv, dv, dd, rank, vix oszlopai modellbemenetek.
A címkék a labels.parquet fájlban vannak. A következő nyitástól hat naptári
hónap áll rendelkezésre a költségekkel számolt nettó 10% elérésére.
A target és expired egymás ellentétei ismert kimenetnél. A loss20 jelzi,
ha a 20%-os esés előbb következett be. Bizonytalan napon belüli sorrendnél
az ambiguous igaz és a loss20 hiányzik. Ezt a veszteségmodell külön szűrje.

A még le nem járt ablak (pending) korai találatnál is kimarad, így nem csak
a gyors nyertesek jelennek meg. Hiányos vagy hibás ár a lezárásig, illetve
tízszeresnél nagyobb felfelé ugrás esetén a lejárt ablak unknown.
A data_pipeline.training.splits(labels, first_year) év, tanító-, kalibráló-
és tesztmaszkokat ad, kizárva a bizonytalan, nyitott és átfedő sorokat.
A maszkokat az azonos sorrendű táblákra alkalmazd, átrendezés után előbb
egyeztesd a kulcsokat. Az előfeldolgozást csak a tanító sorokon illeszd.

A 2013 előtti döntésekhez a prices_9813, a későbbiekhez a prices_all
tartozik. A történelmi tagság ismeretlen (membership=unknown). A ticker
újrafelhasználása és túlélési torzítás miatt ez csak fejlesztési minta.
A #31 szerinti igazolt tagságot és a #44 független tesztjét nem helyettesíti.

A tanítóminta az első hiányzó kereskedési napnál megszakítja az eredmény
követését. A próbakereskedési napló ilyenkor tovább figyel, ezért ugyanaz
a jelzés a mintában ismeretlen, a naplóban később akár sikeres is lehet.

### Piaci környezet (#37)

`python -m data_pipeline.regimes data data/training-v1`

A döntés zárásakor az S&P 500 előző 63 kereskedési napos hozamát,
21 napos évesített szórását és az 50 napos átlaguk feletti papírok arányát
használjuk. A szélesség nevezője csak a teljes 50 napos ablakkal rendelkező
papírokból áll. A 2013-as forrásváltásnál az új fájl előzményeit használjuk.
Évente az időrendi tanítórész egyedi döntési napjain becsüljük a küszöböket.
A felső volatilitási kvartilis stress, egyébként a trend és szélesség egyaránt
legalább medián esetén strong, mindkettő alatta weak, máskor mixed.
Hiányzó mutató esetén unknown. Az állapot nap szerint kapcsolható a #33 soraihoz.

A 2005-től induló fejlesztési tesztszeletek eredménye a #33 árfolyam-proxyn.
A találat a nettó 10% elérése, a veszteség a cél előtti 20%-os esés gyakorisága.
Az ismeretlen, illetve bizonytalan sorrendű esetek miatt a nevezők eltérnek.

| Környezet | Összes sor | Ismert cél | Találat | Ismert sorrend | Veszteség |
|---|---:|---:|---:|---:|---:|
| mixed | 296540 | 287520 | 73,65% | 287455 | 26,67% |
| stress | 339678 | 339675 | 83,00% | 339556 | 23,99% |
| strong | 581873 | 554149 | 72,00% | 554012 | 24,51% |
| weak | 271196 | 263921 | 76,35% | 263861 | 26,97% |

Ezek egymással összefüggő jelöltek, ismeretlen történelmi tagsággal.
A táblázatból nem következik a kiválasztott ajánlások pontossága.

### Tőzsdei kivezetési bejelentések (#31)

Az [EDGAR 2024. januári keresésének](https://efts.sec.gov/LATEST/search-index?forms=25-NSE&dateRange=custom&startdt=2024-01-01&enddt=2024-01-31)
JSON-válaszát mentsd a figyelmen kívül hagyott data mappába.
A SEC hozzáférési szabályai szerint használd. Egy futásban egyetlen
időszak összes találati oldalát add meg. Nagyobb lekérdezésnél a következő
oldalon a from paraméter az előző oldalak összes találatának száma.
Korlátozott vagy változó találatszám esetén szűkítsd az időszakot.

```sh
python -m data_pipeline.notices 2024-01-01 2024-01-31 data/notices.json data/sec25.json
```

A tesztelt válasz SHA-256 lenyomata
`bd1957bb0913a4beca9efe7e98979dd580aaa1954408cb63600cfb4fdef41c5f`.
Az 51 egyedi 25-NSE beadványból a tőzsde CIK-je alapján 13 Nasdaq,
24 NYSE, 5 NYSE American, 5 NYSE Arca és 4 Cboe BZX.
A három további piac azonosítóját az EDGAR válaszában a
`display_names` mezőben szereplő név és CIK alapján ellenőriztük
(sorrendben 0001143313, 0001143362 és 0001417835).
Ha nincs vagy több ismert tőzsde van, a besorolás `OTHER_OR_UNKNOWN`.
A csoportosítás éve a beadás éve.
Mind az 51 kifizetés ismeretlen ebből a forrásból. A beadvány érinthet
más értékpapírt is, így a számokból nem következik a megszűnt cégek száma.

A kimenet helyi ellenőrzőlista. Az accession azonosítja a dokumentumot,
az issuer csak egyértelmű második CIK esetén szerepel értékkel.
A 25-NSE mellett további bejelentések (például Form 25) is szükségesek.
A hatálynapot és a sorozatot külön ellenőrizd a tagsági panelhez.
A beadási dátum nem használható automatikus eladási dátumként.

### A napi forráspár ellenőrzése (#31)

A változatlan `nasdaqlisted.txt` és `otherlisted.txt` fájlt egy helyi
mappába mentsd. A `python -m data_pipeline.directory data/2026-12-18`
parancs a fájlokban szereplő létrehozási időt, a két SHA-256 lenyomatot
és a tőzsdénkénti darabszámokat adja vissza. Eltérő létrehozási idő,
hiányzó zárósor, váratlan fejléc, ismételt szimbólum vagy ismeretlen
teszt- és ETF-jelölés esetén a feldolgozás leáll.

A 2026-12-18 03:01 időbélyegű mintában 13 308 sorból 38 tesztpapír
és további 5 881 ETF kiszűrése után 7 389 maradt. A tesztként is jelölt
ETF csak a tesztek közé számít. A `remaining` oszlop Nasdaq esetén 4 280,
az otherlisted eredeti Exchange kódjai szerint N 2 771, A 307, F 14,
P 13, Z 4, M és V 0. A megmaradt sorok között más értékpapírtípusok is
lehetnek. A létrehozási idő nem igazolja a kereskedési napot vagy az
akkori hozzáférést. A fájlpár önmagában nem bizonyít teljes lefedettséget,
történelmi tagságot, kivezetést vagy stabil részvényazonosságot.

### Kibocsátójelöltek a napi listán

Mentsd helyben az [SEC tickerfájlját](https://www.sec.gov/files/company_tickers_exchange.json)
a letöltés időpontjával együtt. A fájl változik, ezért a megismétléshez
őrizd meg mindhárom bemenetet és a jelentésben szereplő lenyomatokat.

```sh
python -m data_pipeline.directory data/2026-12-18 --sec data/2026-12-18/company_tickers_exchange.json
```

Az `issuer_candidates` a szűrés után megmaradt szimbólumokat a Nasdaq
Trader szerinti tőzsdénként összesíti. A szélső szóközök és a kisbetűk
egységesítése után pontos szimbólumegyezést keres az SEC összes piacán.
Az eltérő CIK-ek száma szerint a besorolás nulla (`missing`), egy
(`unique`) vagy több (`ambiguous`). A tőzsde és a részvényosztály
egyezését külön kell igazolni. A ticker újrafelhasználása miatt az
egyetlen jelölt sem jogosít fel a történelmi panel `matched=1` jelölésére.

A fenti napi mintán 7 389 szimbólumból 6 863 adott egyetlen CIK-jelöltet,
526 nem adott találatot, több jelölt nem volt. Az SEC-fájl SHA-256 lenyomata
`d800509a6c337c9f2359bfb23d30218dd39121993213f5a0dd1296a670b464f6`.
