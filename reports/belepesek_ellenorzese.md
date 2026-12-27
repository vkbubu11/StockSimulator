# Az új belépési szabályok ellenőrzése új cégeken (#80)

Készíti: `python research/entries_check.py`. A terv a futás előtt készült: `docs/entries_protocol.md`.

Minta: NYSE-törzsrészvények, 739 jogosult cég. Döntési időszak: 2016-01-04 – 2026-06-12, 2626 tőzsdenap, hiányos: 0.

## Eredmény

**Egyik szabály sem teljesítette az előre rögzített számszerű feltételeket.** Egyiket sem javaslom bevezetni.

**Előzetes, nem igazolás:** a cégek újak, de a piaci időszak ugyanaz, mint a fejlesztésé. Igazolt javulást a mérés semmilyen eredménynél nem állít, és a program szabálya nem változik.

**Nyitott feltétel:** a #80 érintetlen minta hiányában külön próbakereskedési naplót kér. Ezt nem indítottuk el, mert egyik szabály sem teljesítette a feltételeket, és elutasított szabályt nem aktiválunk. A jegy ezért nyitva marad, a feltétel módosításához külön döntés kell.

## A két belépési szabály (#78)

| Szabály | Választás | Jelzés | Heti átlag | 2–3 jelzéses hét | Üres hét | Leghosszabb szünet (hét) | Célárat elérte | Nettó átlag | Bruttó −40%-nál nagyobb veszteség | Függő / ismeretlen |
|---|---|---|---|---|---|---|---|---|---|---|
| Visszahúzódás | a szabály | 1612 | 2,96 | 98,5% | 2 | 2 | 69,4% | +2,4% | 14 | 0 / 0 |
| Visszahúzódás | kontroll: fundamentális rang | 1612 | 2,96 | 98,5% | 2 | 2 | 71,2% | +2,8% | 19 | 0 / 0 |
| Visszahúzódás | kontroll: hasonló volatilitású cég | 1612 | 2,96 | 98,5% | 2 | 2 | 68,0% | +2,3% | 17 | 0 / 0 |
| Kitörés | a szabály | 1469 | 2,70 | 90,1% | 27 | 3 | 64,9% | +1,3% | 18 | 0 / 0 |
| Kitörés | kontroll: fundamentális rang | 1469 | 2,70 | 90,1% | 27 | 3 | 70,3% | +2,6% | 12 | 0 / 0 |
| Kitörés | kontroll: hasonló volatilitású cég | 1469 | 2,70 | 90,1% | 27 | 3 | 67,2% | +2,0% | 19 | 0 / 0 |

| Szabály | Kontroll | Találati különbség (százalékpont, 95%) | Nettó különbség (százalékpont) | Számszerű feltételek teljesülnek |
|---|---|---|---|---|
| Visszahúzódás | fundamentális rang | -1,7 (-5,2 – +1,5) | -0,4 | nem |
| Visszahúzódás | hasonló volatilitású cég | +1,4 (-0,6 – +3,5) | +0,1 | nem |
| Kitörés | fundamentális rang | -5,3 (-9,1 – -1,7) | -1,4 | nem |
| Kitörés | hasonló volatilitású cég | -2,2 (-4,6 – +0,0) | -0,7 | nem |

## Egyszerre egy cég

A nap legmagasabb pontszámú jelzése, amikor szabad a pénz. Az ismeretlen kimenet bukásnak számít.

| Szabály | Ügylet | Célárat nem érte el | Nettó átlag | Legrosszabb |
|---|---|---|---|---|
| Visszahúzódás | 37 | 13 | +2,1% | -36,9% |
| Kitörés | 35 | 13 | +1,8% | -22,9% |

## Heti adaptív küszöb (#79)

| Szabály | Választás | Jelzés | Heti átlag | 2–3 jelzéses hét | Üres hét | Leghosszabb szünet (hét) | Célárat elérte | Nettó átlag | Bruttó −40%-nál nagyobb veszteség | Függő / ismeretlen |
|---|---|---|---|---|---|---|---|---|---|---|
| Visszahúzódás(0.05), küszöb 1,25 | fix küszöb | 3186 | 5,85 | 20,6% | 113 | 18 | 68,6% | +2,5% | 28 | 0 / 0 |
| Visszahúzódás(0.05), küszöb 1,25 | adaptív | 1161 | 2,13 | 78,7% | 71 | 18 | 67,3% | +1,9% | 9 | 0 / 0 |
| Visszahúzódás(0.05), küszöb 0,00 | fix küszöb | 6213 | 11,40 | 15,2% | 23 | 4 | 69,4% | +2,2% | 85 | 0 / 0 |
| Visszahúzódás(0.05), küszöb 0,00 | adaptív | 1448 | 2,66 | 99,6% | 2 | 2 | 68,1% | +2,2% | 11 | 0 / 0 |
| Kitörés(126; 1.5), küszöb 1,97 | fix küszöb | 2471 | 4,53 | 27,9% | 87 | 7 | 65,0% | +1,5% | 31 | 0 / 0 |
| Kitörés(126; 1.5), küszöb 1,97 | adaptív | 1096 | 2,01 | 73,6% | 79 | 7 | 65,9% | +1,2% | 16 | 0 / 0 |
| Kitörés(126; 1.5), küszöb 1,50 | fix küszöb | 3959 | 7,26 | 17,4% | 52 | 6 | 64,8% | +1,4% | 57 | 0 / 0 |
| Kitörés(126; 1.5), küszöb 1,50 | adaptív | 1311 | 2,41 | 87,5% | 39 | 5 | 65,3% | +1,4% | 17 | 0 / 0 |

| Szabály | Kontroll | Találati különbség (százalékpont, 95%) | Nettó különbség (százalékpont) | Számszerű feltételek teljesülnek |
|---|---|---|---|---|
| Visszahúzódás(0.05), küszöb 1,25 | fix küszöb | -1,3 (-4,2 – +1,3) | -0,6 | nem |
| Visszahúzódás(0.05), küszöb 0,00 | fix küszöb (másodlagos) | -1,3 (-4,8 – +2,0) | -0,0 | nem |
| Kitörés(126; 1.5), küszöb 1,97 | fix küszöb | +0,9 (-1,5 – +3,4) | -0,3 | nem |
| Kitörés(126; 1.5), küszöb 1,50 | fix küszöb (másodlagos) | +0,5 (-2,6 – +3,6) | +0,0 | nem |

## Korlátok

- Az első futás eredmény előtt megállt egy hibás árfolyamsoron (HUBB, 2021-05-05: a nyitó a napi minimum alatt). Az ilyen nap most hiányzónak számít, ahogy a próbakereskedési naplóban is.
- Csak ma is jegyzett cégek szerepelnek (#31), ezért az összes arány szépített. A kontrollok ugyanebből a körből valók.
- A különböző cégek ügyletei időben átfednek. Ezt a 26 hetes blokkok kezelik, de a válságok száma ettől nem nő.
- A NYSE-mintát a #12 a fagyasztott szabállyal már egyszer mérte. Ezeket a szabályokat nem.
- A #44 mintájához és a 2026-12-18 utáni adatokhoz a mérés nem nyúl.
