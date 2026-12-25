# Long jelöltek kockázata időrendi teszten (#70)

Készíti: `python research/downside_cases.py`, majd `python research/long_risk.py`. Definíciók: [docs/metrics.md](../docs/metrics.md).

Belépés a jelzés utáni nyitón, nettó +10% célár, 6 naptári hónap, 0,45% és legalább 7 USD díj oldalanként, 2000 USD. **Súlyos veszteség:** a lezárt ügylet nettó hozama legfeljebb -40,0%. A kivezetés −100%-nak számít.

Tesztévek: 2018–2026, csak VIX-jeles napok. A tanító és a kalibráló ügyletek a következő blokk kezdete előtt lezárultak. A mérésben egy cég új ügylete csak az előző lezárása után számít.

**Következtetés** (kézzel írt, a 2026-12-25-i futás alapján)

1. **Egyik új sorrend sem jobb a fundamentális rangsornál.** A nettó várható értékben egyik körben sincs a hibahatáron túli javulás.
2. **A célár esélyére vagy a gyors kilépésre rendezés többe kerül.** A széles körben 4–6 nappal rövidebb a lekötött idő, de 1,3–2,5 százalékponttal több a súlyos veszteség.
3. **A becsült veszteségesély nem jelez előre.** A legkockázatosabbnak mondott ötödben a súlyos veszteség ritkább volt az átlagnál, és a Brier-érték rosszabb, mint ha mindenki a korábbi gyakoriságot kapná.
4. **Az esés mélysége belépéskor nem látszik, utólag viszont döntő.** A nagy és erős cégek ügyleteinek 20%-a előbb 20%-ot esett. Ezek 72%-a így is elérte a célárat, a többi átlagosan 25%-ot vesztett.
5. **A fagyasztott szabály marad.** A körében nem volt súlyos veszteség, de ezt a szűrőt ugyanezen a mintán választottuk, és a független NYSE-próbán 14 ügyletből 2 elbukott.

Az egyszerre egy céget tartó táblában a lekötött idő szerinti sorrend 33 ügyletből 2, a kontroll 26-ból 4 sikertelent adott. Ez néhány ügylet különbsége a hat próbált módszer legjobbjánál, ezért nem bizonyíték.

## Belépéskor ismert adatok: a napi jelöltek jobbik fele

Minden módszer ugyanabból a napi listából, azonos lefedettséggel választ. A különbség a kontrollhoz képest értendő, a zárójelben a 95%-os tartomány teljes piaci epizódok újramintázásából.

### Széles kör

130 458 jelölt, 1189 cég, 398 nap, 21 epizód, ismeretlen kimenet 1. Átfedés nélkül 9 993 ügylet: nettó átlag +3,1%, célár 83,9%, súlyos veszteség 5,8%.

| Sorrend alapja | Ügylet | Célárat elérte | Súlyos veszteség | Különbség (százalékpont) | Nettó várható érték | Különbség (százalékpont) | Lekötött idő (tőzsdenap) | Különbség (nap) |
|---|---|---|---|---|---|---|---|---|
| fundamentális rangsor (kontroll) | 5 481 | 83,9% | 4,4% | – | +3,9% | – | 40 | – |
| a célár esélye, logisztikus regresszió | 5 823 | 86,1% | 6,3% | +1,9 (+0,8 – +3,6) | +3,3% | -0,6 (-1,6 – +0,2) | 34 | -6,1 (-8,6 – -4,2) |
| a célár esélye, döntési fák (GBM) | 6 602 | 85,4% | 5,7% | +1,3 (+0,6 – +2,6) | +3,5% | -0,4 (-1,1 – +0,1) | 36 | -4,1 (-5,7 – -2,7) |
| a súlyos veszteség esélye, logisztikus regresszió | 5 726 | 83,9% | 4,5% | +0,1 (-0,5 – +0,6) | +3,8% | -0,1 (-0,5 – +0,4) | 40 | +0,0 (-1,5 – +1,0) |
| a súlyos veszteség esélye, döntési fák (GBM) | 6 600 | 84,5% | 5,0% | +0,7 (+0,1 – +1,4) | +3,7% | -0,2 (-0,8 – +0,3) | 38 | -1,6 (-3,2 – +0,0) |
| várható nettó hozam, lineáris | 5 763 | 84,9% | 5,1% | +0,7 (-0,1 – +1,6) | +3,6% | -0,2 (-0,8 – +0,4) | 37 | -2,7 (-3,9 – -1,7) |
| várható lekötött idő, lineáris | 5 804 | 85,8% | 6,8% | +2,5 (+1,1 – +4,6) | +2,9% | -0,9 (-2,2 – -0,0) | 34 | -5,9 (-7,9 – -4,4) |

### Nagy és erős cégek

5 261 jelölt, 157 cég, 386 nap, 19 epizód, ismeretlen kimenet 0. Átfedés nélkül 507 ügylet: nettó átlag +7,8%, célár 93,1%, súlyos veszteség 1,8%.

| Sorrend alapja | Ügylet | Célárat elérte | Súlyos veszteség | Különbség (százalékpont) | Nettó várható érték | Különbség (százalékpont) | Lekötött idő (tőzsdenap) | Különbség (nap) |
|---|---|---|---|---|---|---|---|---|
| fundamentális rangsor (kontroll) | 283 | 94,0% | 1,8% | – | +7,8% | – | 26 | – |
| a célár esélye, logisztikus regresszió | 271 | 92,3% | 1,5% | -0,3 (-2,4 – +0,7) | +7,5% | -0,2 (-1,5 – +0,7) | 29 | +2,6 (-6,7 – +5,6) |
| a célár esélye, döntési fák (GBM) | 306 | 91,8% | 2,3% | +0,5 (-1,4 – +4,0) | +7,3% | -0,5 (-3,7 – +1,5) | 28 | +2,3 (-6,0 – +7,7) |
| a súlyos veszteség esélye, logisztikus regresszió | 303 | 92,4% | 2,0% | +0,2 (-5,2 – +3,3) | +7,6% | -0,1 (-1,6 – +3,2) | 28 | +1,9 (-11,8 – +5,1) |
| a súlyos veszteség esélye, döntési fák (GBM) | 329 | 92,7% | 1,5% | -0,2 (-5,1 – +2,9) | +7,9% | +0,1 (-1,4 – +2,8) | 27 | +0,7 (-13,0 – +3,8) |
| várható nettó hozam, lineáris | 287 | 93,0% | 1,4% | -0,4 (-5,3 – +1,8) | +7,8% | +0,1 (-1,4 – +3,2) | 27 | +0,5 (-10,4 – +3,3) |
| várható lekötött idő, lineáris | 263 | 93,5% | 1,9% | +0,1 (-4,2 – +3,9) | +7,9% | +0,2 (-2,4 – +2,7) | 27 | +1,0 (-11,8 – +5,6) |

### A fagyasztott szabály köre

1 315 jelölt, 62 cég, 240 nap, 10 epizód, ismeretlen kimenet 0. Átfedés nélkül 150 ügylet: nettó átlag +9,8%, célár 98,0%, súlyos veszteség 0,0%.

| Sorrend alapja | Ügylet | Célárat elérte | Súlyos veszteség | Különbség (százalékpont) | Nettó várható érték | Különbség (százalékpont) | Lekötött idő (tőzsdenap) | Különbség (nap) |
|---|---|---|---|---|---|---|---|---|
| fundamentális rangsor (kontroll) | 92 | 100,0% | 0,0% | – | +10,0% | – | 22 | – |
| a célár esélye, logisztikus regresszió | 92 | 97,8% | 0,0% | +0,0 (+0,0 – +0,0) | +9,8% | -0,2 (-0,2 – +0,0) | 22 | -0,8 (-7,1 – +0,2) |
| a célár esélye, döntési fák (GBM) | 99 | 98,0% | 0,0% | +0,0 (+0,0 – +0,0) | +9,9% | -0,1 (-0,1 – +0,0) | 21 | -1,5 (-11,1 – +0,2) |
| a súlyos veszteség esélye, logisztikus regresszió | 91 | 97,8% | 0,0% | +0,0 (+0,0 – +0,0) | +9,8% | -0,2 (-0,2 – +0,0) | 22 | -0,5 (-6,4 – +1,8) |
| a súlyos veszteség esélye, döntési fák (GBM) | 90 | 97,8% | 0,0% | +0,0 (+0,0 – +0,0) | +9,8% | -0,2 (-0,2 – +0,0) | 21 | -1,4 (-8,2 – +1,3) |
| várható nettó hozam, lineáris | 94 | 97,9% | 0,0% | +0,0 (+0,0 – +0,0) | +9,8% | -0,2 (-0,2 – +0,0) | 23 | +0,2 (-12,7 – +2,2) |
| várható lekötött idő, lineáris | 85 | 97,6% | 0,0% | +0,0 (+0,0 – +0,0) | +9,8% | -0,2 (-0,3 – +0,0) | 25 | +2,9 (-8,8 – +4,8) |

## Egyszerre egy cég

A nap első helyezettje, amikor szabad a pénz.

| Kör | Sorrend alapja | Ügylet | Célárat nem érte el | Súlyos veszteség | Nettó átlag | Legrosszabb | Lekötött idő átlaga |
|---|---|---|---|---|---|---|---|
| Nagy és erős cégek | fundamentális rangsor (kontroll) | 26 | 4 | 2 | +3,2% | -60,7% | 41 |
| Nagy és erős cégek | a célár esélye, logisztikus regresszió | 27 | 5 | 1 | +2,8% | -60,7% | 38 |
| Nagy és erős cégek | a célár esélye, döntési fák (GBM) | 25 | 4 | 2 | +1,9% | -59,2% | 35 |
| Nagy és erős cégek | a súlyos veszteség esélye, logisztikus regresszió | 26 | 3 | 1 | +5,3% | -59,2% | 41 |
| Nagy és erős cégek | a súlyos veszteség esélye, döntési fák (GBM) | 21 | 5 | 2 | -0,4% | -60,7% | 48 |
| Nagy és erős cégek | várható nettó hozam, lineáris | 35 | 4 | 2 | +5,1% | -59,2% | 26 |
| Nagy és erős cégek | várható lekötött idő, lineáris | 33 | 2 | 1 | +7,0% | -60,7% | 24 |
| A fagyasztott szabály köre | fundamentális rangsor (kontroll) | 19 | 0 | 0 | +10,0% | +10,0% | 29 |
| A fagyasztott szabály köre | a célár esélye, logisztikus regresszió | 17 | 0 | 0 | +10,0% | +10,0% | 32 |
| A fagyasztott szabály köre | a célár esélye, döntési fák (GBM) | 19 | 0 | 0 | +10,0% | +10,0% | 28 |
| A fagyasztott szabály köre | a súlyos veszteség esélye, logisztikus regresszió | 17 | 0 | 0 | +10,0% | +10,0% | 31 |
| A fagyasztott szabály köre | a súlyos veszteség esélye, döntési fák (GBM) | 22 | 0 | 0 | +10,0% | +10,0% | 24 |
| A fagyasztott szabály köre | várható nettó hozam, lineáris | 17 | 0 | 0 | +10,0% | +10,0% | 32 |
| A fagyasztott szabály köre | várható lekötött idő, lineáris | 20 | 0 | 0 | +10,0% | +10,0% | 27 |

## Kalibráció

Az esélyek a tesztév előtti két év lezárt ügyletein kalibráltak. Az alap mindenkire ugyanezt a korábbi gyakoriságot mondja. Kisebb Brier-érték jobb.

| Kör | Kérdés | Modell | Ügylet | Becslés átlaga | Tény | Brier | Brier, alap | Legmagasabb ötöd: becslés / tény |
|---|---|---|---|---|---|---|---|---|
| Széles kör | eléri a célárat | logisztikus regresszió | 9 993 | 88,7% | 83,9% | 0,1424 | 0,1426 | 93,2% / 74,9% |
| Széles kör | eléri a célárat | döntési fák (GBM) | 9 993 | 88,7% | 83,9% | 0,1425 | 0,1426 | 93,2% / 74,3% |
| Széles kör | súlyos veszteség | logisztikus regresszió | 9 993 | 5,0% | 5,8% | 0,0573 | 0,0565 | 9,3% / 5,3% |
| Széles kör | súlyos veszteség | döntési fák (GBM) | 9 993 | 7,1% | 5,8% | 0,0623 | 0,0565 | 20,0% / 4,4% |
| Nagy és erős cégek | eléri a célárat | logisztikus regresszió | 507 | 90,4% | 93,1% | 0,0669 | 0,0669 | 92,6% / 91,2% |
| Nagy és erős cégek | eléri a célárat | döntési fák (GBM) | 507 | 90,3% | 93,1% | 0,0671 | 0,0669 | 92,6% / 91,2% |
| Nagy és erős cégek | súlyos veszteség | logisztikus regresszió | 507 | 5,3% | 1,8% | 0,0200 | 0,0182 | 7,6% / 1,0% |
| Nagy és erős cégek | súlyos veszteség | döntési fák (GBM) | 507 | 6,7% | 1,8% | 0,0242 | 0,0182 | 15,0% / 1,0% |
| A fagyasztott szabály köre | eléri a célárat | logisztikus regresszió | 150 | 91,0% | 98,0% | 0,0259 | 0,0259 | 92,3% / 96,7% |
| A fagyasztott szabály köre | eléri a célárat | döntési fák (GBM) | 150 | 90,9% | 98,0% | 0,0260 | 0,0259 | 92,4% / 96,7% |
| A fagyasztott szabály köre | súlyos veszteség | logisztikus regresszió | 150 | 5,5% | 0,0% | 0,0032 | 0,0008 | 6,8% / 0,0% |
| A fagyasztott szabály köre | súlyos veszteség | döntési fák (GBM) | 150 | 6,4% | 0,0% | 0,0061 | 0,0008 | 11,3% / 0,0% |

## Csak utólag ismert események

Ezek a belépéskor nem láthatók, ezért kiválasztásra nem használhatók. Azt írják le, hogyan zárulnak az ügyletek.

| Kör | Lefolyás | Ügylet | Arány | Nettó átlag | Medián lekötött idő | Végül elérte a célárat |
|---|---|---|---|---|---|---|
| Széles kör | célár 20%-os esés nélkül | 6 987 | 69,9% | +10,0% | 9 | 100,0% |
| Széles kör | előbb 20%-os esés | 2 931 | 29,3% | -13,2% | 124 | 47,6% |
| Széles kör | – ebből végül célár | 1 396 | 14,0% | +10,0% | 50 | 100,0% |
| Széles kör | – ebből lejárt vagy kivezették | 1 535 | 15,4% | -34,4% | 126 | 0,0% |
| Széles kör | lejárt 20%-os esés nélkül | 75 | 0,8% | -3,8% | 128 | 0,0% |
| Nagy és erős cégek | célár 20%-os esés nélkül | 399 | 78,7% | +10,0% | 8 | 100,0% |
| Nagy és erős cégek | előbb 20%-os esés | 102 | 20,1% | +0,0% | 50 | 71,6% |
| Nagy és erős cégek | – ebből végül célár | 73 | 14,4% | +10,0% | 36 | 100,0% |
| Nagy és erős cégek | – ebből lejárt vagy kivezették | 29 | 5,7% | -25,1% | 129 | 0,0% |
| Nagy és erős cégek | lejárt 20%-os esés nélkül | 6 | 1,2% | -4,2% | 129 | 0,0% |
| A fagyasztott szabály köre | célár 20%-os esés nélkül | 111 | 74,0% | +10,0% | 6 | 100,0% |
| A fagyasztott szabály köre | előbb 20%-os esés | 38 | 25,3% | +9,5% | 40 | 94,7% |
| A fagyasztott szabály köre | – ebből végül célár | 36 | 24,0% | +10,0% | 38 | 100,0% |
| A fagyasztott szabály köre | – ebből lejárt vagy kivezették | 2 | 1,3% | +1,3% | 129 | 0,0% |
| A fagyasztott szabály köre | lejárt 20%-os esés nélkül | 1 | 0,7% | +3,7% | 128 | 0,0% |

## Korlátok

- **#31:** nincs teljes, történelmi részvénylista. A minta ma is jegyzett NASDAQ-cégekből áll, a kivezetett és csődbe ment papírok hiányoznak, ezért a súlyos veszteség aránya valószínűleg alulbecsült.
- A 3 éves árszűrőt a 2013–2026-os minta átnézése után választottuk. A fagyasztott szabály köre ezért nem független próba.
- A #44 mintájához (2027-től) és a 2026-12-18 utáni döntésekhez a mérés nem nyúl.
- Hat módszert vetettünk össze három körben. Ennyi próbából egy-egy kedvező sor véletlenül is előfordul.
