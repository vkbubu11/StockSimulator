# Előre jelezhető-e a nagy esés a célár előtt?

Készíti: `python research/downside_cases.py`, majd `python research/downside_report.py`. Definíciók: [docs/metrics.md](../docs/metrics.md).

**Veszteség:** a papír előbb esik 20%-ot a vételár alá, mint hogy elérné a nettó +10%-ot (6 naptári hónap). Tesztévek: 2017–2026; minden év előrejelzése csak a legalább két évvel korábban lezárult esetekből tanul.

**Következtetés** (kézzel írt, a 2026-12-17-i futás alapján)

1. A −20%-os esést egyik modell sem jelzi jobban a meglévő fundamentális rangsornál: a különbségek hibahatára mindenhol átlóg a nullán, vagy rosszabb a modell. Modellt ezért nem építünk be.
2. A „nagy és erős” kör szűrése valódi védelem: kevesebb a −20%-os esés és a végleges kudarc is.
3. A 3 éves szűrő a végleges kudarcot csökkenti, a széles körben is; a közbenső −20%-os esést nem. Aki használja, annak a nagy átmeneti eséssel számolnia kell.

## Széles kör, jeles napok (volatilitás ≥ 50%, cégérték ≥ 300M USD)

130 457 eset, 1189 cég, 398 nap, 21 epizód. Veszteség: 22,7%, nem érte el a célt: 12,1%.

| Módszer | PR-AUC | Veszteség a megtartottak közt 75 / 50 / 25%-nál | Kihagyott nagy bukás (50%) | Téves riasztás (50%) | Nem érte el a célt (50%) | Különbség a fundamentális rangsorhoz, 50% (95%) |
|---|---|---|---|---|---|---|
| fundamentális rangsor | 0,242 | 22,0% / 21,2% / 19,7% | 46,6% | 75,8% | 12,5% | – |
| volatilitás | 0,248 | 21,8% / 20,8% / 20,7% | 45,8% | 75,4% | 13,8% | -0,4 (-1,5 – +1,4) |
| 3 éves árváltozás | 0,218 | 23,3% / 24,0% / 24,1% | 52,7% | 78,6% | 12,3% | +2,8 (+0,7 – +4,1) |
| logisztikus regresszió | 0,252 | 21,7% / 20,6% / 19,4% | 45,4% | 75,2% | 12,9% | -0,5 (-1,6 – +1,1) |
| döntési fák (GBM) | 0,226 | 22,8% / 22,4% / 21,9% | 49,2% | 77,0% | 12,8% | +1,2 (-0,0 – +2,5) |

## Nagy és erős cégek, jeles napok (a program köre)

5 261 eset, 157 cég, 386 nap, 19 epizód. Veszteség: 13,1%, nem érte el a célt: 6,1%.

| Módszer | PR-AUC | Veszteség a megtartottak közt 75 / 50 / 25%-nál | Kihagyott nagy bukás (50%) | Téves riasztás (50%) | Nem érte el a célt (50%) | Különbség a fundamentális rangsorhoz, 50% (95%) |
|---|---|---|---|---|---|---|
| fundamentális rangsor | 0,119 | 12,5% / 12,1% / 12,9% | 45,6% | 86,0% | 5,3% | – |
| volatilitás | 0,179 | 12,5% / 13,0% / 13,0% | 48,9% | 86,9% | 8,4% | +0,9 (-3,8 – +3,1) |
| 3 éves árváltozás | 0,137 | 13,9% / 15,1% / 15,0% | 56,9% | 88,9% | 6,2% | +3,0 (-4,1 – +4,4) |
| logisztikus regresszió | 0,128 | 13,5% / 13,3% / 14,0% | 49,9% | 87,1% | 7,8% | +1,2 (-2,4 – +5,9) |
| döntési fák (GBM) | 0,128 | 13,5% / 13,6% / 15,8% | 51,1% | 87,4% | 6,9% | +1,5 (-1,2 – +6,8) |

## Széles kör, jeles napok, 2021–2026

70 931 eset, 1014 cég, 213 nap, 14 epizód. Veszteség: 28,5%, nem érte el a célt: 16,9%.

| Módszer | PR-AUC | Veszteség a megtartottak közt 75 / 50 / 25%-nál | Kihagyott nagy bukás (50%) | Téves riasztás (50%) | Nem érte el a célt (50%) | Különbség a fundamentális rangsorhoz, 50% (95%) |
|---|---|---|---|---|---|---|
| fundamentális rangsor | 0,294 | 28,3% / 27,3% / 25,2% | 47,7% | 70,2% | 17,6% | – |
| volatilitás | 0,290 | 28,3% / 28,0% / 28,4% | 48,9% | 70,9% | 18,9% | +0,7 (-0,9 – +2,4) |
| 3 éves árváltozás | 0,281 | 29,0% / 29,0% / 28,2% | 50,8% | 71,9% | 17,0% | +1,8 (+0,0 – +3,6) |
| logisztikus regresszió | 0,307 | 27,8% / 27,4% / 27,4% | 47,9% | 70,3% | 18,3% | +0,1 (-1,3 – +1,4) |
| döntési fák (GBM) | 0,295 | 28,6% / 28,5% / 28,7% | 49,9% | 71,4% | 17,8% | +1,3 (-1,2 – +3,0) |

## Nagy és erős cégek, jeles napok, 2021–2026

1 205 eset, 67 cég, 206 nap, 15 epizód. Veszteség: 17,8%, nem érte el a célt: 7,4%.

| Módszer | PR-AUC | Veszteség a megtartottak közt 75 / 50 / 25%-nál | Kihagyott nagy bukás (50%) | Téves riasztás (50%) | Nem érte el a célt (50%) | Különbség a fundamentális rangsorhoz, 50% (95%) |
|---|---|---|---|---|---|---|
| fundamentális rangsor | 0,203 | 16,0% / 18,0% / 22,4% | 47,9% | 82,3% | 6,3% | – |
| volatilitás | 0,226 | 17,5% / 15,9% / 15,6% | 42,3% | 80,4% | 8,2% | -2,1 (-7,0 – +1,8) |
| 3 éves árváltozás | 0,190 | 15,9% / 15,7% / 15,9% | 41,9% | 80,3% | 6,3% | -2,3 (-5,8 – +1,7) |
| logisztikus regresszió | 0,187 | 18,8% / 20,8% / 24,4% | 55,3% | 84,8% | 11,2% | +2,8 (-5,3 – +7,9) |
| döntési fák (GBM) | 0,181 | 19,6% / 19,8% / 22,0% | 52,6% | 83,9% | 10,5% | +1,7 (-3,4 – +5,1) |

## Egyszerű cégszűrők, jeles napok, 2013–2026

| Szűrő | Eset | Cég | −20% a célár előtt | Különbség a kimaradókhoz (95%) | Nem érte el a célt | Különbség (95%) |
|---|---|---|---|---|---|---|
| nagy és erős (a széles körön belül) | 5 261 | 157 | 13,1% | -10,1 (-12,6 – -3,4) | 6,1% | -6,4 (-10,3 – -2,9) |
| 3 éve nem volt olcsóbb (a széles körön belül) | 44 444 | 794 | 21,5% | -1,9 (-6,9 – +2,3) | 9,5% | -4,1 (-6,3 – -2,2) |
| 3 éve nem volt olcsóbb (a nagy és erős cégeken belül) | 1 315 | 62 | 12,5% | -0,8 (-20,9 – +2,0) | 0,7% | -7,2 (-10,6 – -4,1) |

PR-AUC: véletlen sorrendnél a veszteség alaparányával egyenlő. A „megtartott” arány naponta értendő, naponta legalább egy cég marad.

## Mi számít a modellben?

A logisztikus regresszió átlagos súlyai (napi rangsorok; pozitív = kockázatosabb), és hogy hány tesztévben volt azonos az előjel.

| Bemenet | Mikortól ismert | Súly | Azonos előjel |
|---|---|---|---|
| távolság a 252 napos csúcstól | a döntés napjának zárása | -0,21 | 10 / 10 |
| legrosszabb nap, 252 nap | a döntés napjának zárása | -0,19 | 10 / 10 |
| cégérték | a SEC-beadás utáni nap | -0,13 | 10 / 10 |
| részvényhígítás, 1 év | a SEC-beadás utáni nap | +0,12 | 10 / 10 |
| 63 napos hozam | a döntés napjának zárása | +0,11 | 10 / 10 |
| 252 napos hozam | a döntés napjának zárása | +0,10 | 10 / 10 |
| eszköznövekedés | a SEC-beadás utáni nap | +0,08 | 10 / 10 |
| készpénzégetés | a SEC-beadás utáni nap | -0,07 | 8 / 10 |
| 756 napos árváltozás | a döntés napjának zárása | -0,06 | 8 / 10 |
| működési cash flow / eszközök | a SEC-beadás utáni nap | -0,06 | 8 / 10 |
| éjszakai (nyitási) ugrások szórása, 126 nap | a döntés napjának zárása | -0,05 | 10 / 10 |
| fundamentális pontszám | a SEC-beadás utáni nap | -0,04 | 9 / 10 |
| lefelé irányuló volatilitás, 63 nap | a döntés napjának zárása | +0,04 | 6 / 10 |
| elhatárolások | a SEC-beadás utáni nap | +0,04 | 8 / 10 |
| 20 napos medián forgalom | a döntés napjának zárása | -0,04 | 9 / 10 |
| eladósodottság | a SEC-beadás utáni nap | -0,03 | 8 / 10 |
| −5% alatti nyitási rések száma, 252 nap | a döntés napjának zárása | -0,03 | 7 / 10 |
| F-pontszám | a SEC-beadás utáni nap | -0,03 | 8 / 10 |
| volatilitás, 63 nap | a döntés napjának zárása | -0,02 | 7 / 10 |
| a lefelé irányuló rész aránya, 252 nap | a döntés napjának zárása | +0,02 | 7 / 10 |
| éves ROA | a SEC-beadás utáni nap | -0,01 | 7 / 10 |
| készpénz / cégérték | a SEC-beadás utáni nap | +0,01 | 6 / 10 |
| piaci béta, 252 nap | a döntés napjának zárása | -0,00 | 6 / 10 |
