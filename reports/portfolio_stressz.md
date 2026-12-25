# Portfóliókorlátok és végrehajtási költségek (#72)

Készíti: `python research/downside_cases.py`, majd `python research/portfolio_stress.py`.

Időszak: 2018-02-05 – 2026-12-14. A szűk kör a fagyasztott szabály (248 nap, 1324 jelölt, 65 cég), a széles kör ugyanez a 3 éves árszűrő nélkül (397 nap, 5441 jelölt, 170 cég). A jelöltek forgalma legalább 5M USD, szigorúbb a szabály 1M USD-s küszöbénél. Azonos rangnál ábécérend dönt, mert múltbeli modell-esély nincs. Pozíciónként 2000 USD, a tőke a helyek számával nő, nincs újrabefektetés.

**Következtetés** (kézzel írt, a 2026-12-25-i futás alapján)

1. **Egyetlen pozíciónál a szektor- és korrelációs korlát nem számít.** A szűk kör jelöltjeinek 98,5%-a azért marad ki, mert a pénzt már leköti egy cég (89% másik papír, 10% ugyanaz). A korlátok csak több pozíciónál szűrnek.
2. **Egy nagy veszteség leállíthatja a fix összegű számlát.** A széles körben a −60,7%-os ügylet után nem maradt 2000 USD a következő vételre, ezért 918 jelölt készpénzhiány miatt esett ki, és a számla mínuszban ragadt.
3. **Több pozíciónál a 0,5-ös korrelációs korlát kisebb visszaeséssel járt** (3 pozíció: 43,1% helyett 19,8%, a széles körben 56,1% helyett 38,5%). Ez néhány tucat, időben összefüggő ügylet, ezért nem bizonyíték, és a szabály egy pozíciót tart.
4. **A szűk kör eredménye kis csúszásra nem érzékeny.** 0,25%-ig ugyanannyi ügylet zárul, 2%-nál 19 helyett 15, és az átlagos tartás 29-ről 41 napra nő. A széles körben a sorrend is változik a költséggel, ezért ott az összegek közti különbség nagyrészt véletlen.
5. **500 USD-s pozíciónál a 7 USD-s minimumdíj miatt +12,9% emelkedés kell** a nettó 10%-hoz, 2000 USD-nél +11,0%.

A szűk kör hibátlan találati aránya nem előrejelzés: a 3 éves árszűrőt ugyanezen a mintán választottuk, és a független NYSE-próbán 14 ügyletből 2 elbukott. A nyitott pozíció menet közben 56,8%-os visszaesést is mutatott.

## Korlátok

### Szűk kör

| Beállítás | Lezárt ügylet | Célárat elérte | Nettó átlag | Legrosszabb | Teljes hozam | Max. visszaesés | Átlagos napi kitettség | Napok pozícióval |
|---|---|---|---|---|---|---|---|---|
| 1 pozíció (a szabály) | 19 (+1 nyitott) | 19 | +10,0% | +10,0% | +170,7% | 56,8% | 18,5% | 33,6% |
| 3 pozíció | 45 (+1 nyitott) | 45 | +10,0% | +10,0% | +143,6% | 43,1% | 12,4% | 34,5% |
| 3 pozíció, ágazatonként 1 | 36 (+1 nyitott) | 36 | +10,0% | +10,0% | +113,6% | 48,1% | 12,1% | 33,2% |
| 3 pozíció, korreláció ≤ 0,75 | 44 (+1 nyitott) | 44 | +10,0% | +10,0% | +140,2% | 32,1% | 11,5% | 34,5% |
| 3 pozíció, korreláció ≤ 0,5 | 39 (+1 nyitott) | 39 | +10,0% | +10,0% | +123,6% | 19,8% | 10,6% | 34,5% |
| 3 pozíció, mindkét korlát (0,75) | 37 (+1 nyitott) | 37 | +10,0% | +10,0% | +116,9% | 28,4% | 11,5% | 33,3% |
| 5 pozíció | 57 (+1 nyitott) | 57 | +10,0% | +10,0% | +110,1% | 34,9% | 10,3% | 34,5% |
| 5 pozíció, mindkét korlát (0,75) | 47 (+1 nyitott) | 46 | +9,9% | +3,7% | +88,9% | 17,2% | 9,5% | 33,3% |

Elutasított jelöltek, szűk kör (egy jelölt több napon is szerepelhet; mindig az első ok számít):

| Beállítás | korrelációs korlát | már tartott papír | nincs szabad hely | ágazati korlát | ismeretlen ágazat |
|---|---|---|---|---|---|
| 1 pozíció (a szabály) | 0 | 128 | 1 175 | 0 | 0 |
| 3 pozíció | 0 | 323 | 954 | 0 | 0 |
| 3 pozíció, ágazatonként 1 | 0 | 271 | 974 | 39 | 2 |
| 3 pozíció, korreláció ≤ 0,75 | 12 | 289 | 977 | 0 | 0 |
| 3 pozíció, korreláció ≤ 0,5 | 284 | 318 | 681 | 0 | 0 |
| 3 pozíció, mindkét korlát (0,75) | 22 | 255 | 959 | 47 | 2 |
| 5 pozíció | 0 | 375 | 890 | 0 | 0 |
| 5 pozíció, mindkét korlát (0,75) | 42 | 333 | 681 | 217 | 2 |

### Széles kör

| Beállítás | Lezárt ügylet | Célárat elérte | Nettó átlag | Legrosszabb | Teljes hozam | Max. visszaesés | Átlagos napi kitettség | Napok pozícióval |
|---|---|---|---|---|---|---|---|---|
| 1 pozíció (a szabály) | 12 | 10 | -0,1% | -60,7% | -1,3% | 51,3% | 13,6% | 24,1% |
| 3 pozíció | 79 (+3 nyitott) | 71 | +5,8% | -59,2% | +146,9% | 56,1% | 19,6% | 61,1% |
| 3 pozíció, ágazatonként 1 | 71 (+3 nyitott) | 63 | +5,4% | -59,2% | +121,8% | 56,1% | 20,8% | 61,1% |
| 3 pozíció, korreláció ≤ 0,75 | 79 (+3 nyitott) | 71 | +5,8% | -59,2% | +146,9% | 56,1% | 18,8% | 61,2% |
| 3 pozíció, korreláció ≤ 0,5 | 77 (+3 nyitott) | 70 | +6,1% | -59,2% | +150,3% | 38,5% | 18,5% | 60,6% |
| 3 pozíció, mindkét korlát (0,75) | 71 (+3 nyitott) | 63 | +5,4% | -59,2% | +121,8% | 56,1% | 20,8% | 61,1% |
| 5 pozíció | 118 (+5 nyitott) | 106 | +5,6% | -84,2% | +128,3% | 41,2% | 17,8% | 61,2% |
| 5 pozíció, mindkét korlát (0,75) | 124 (+4 nyitott) | 113 | +6,0% | -84,2% | +146,6% | 41,8% | 15,9% | 63,3% |

Elutasított jelöltek, széles kör (egy jelölt több napon is szerepelhet; mindig az első ok számít):

| Beállítás | nincs elég készpénz | korrelációs korlát | már tartott papír | nincs szabad hely | ágazati korlát | ismeretlen ágazat |
|---|---|---|---|---|---|---|
| 1 pozíció (a szabály) | 918 | 0 | 140 | 4 348 | 0 | 0 |
| 3 pozíció | 0 | 0 | 576 | 4 760 | 0 | 0 |
| 3 pozíció, ágazatonként 1 | 0 | 0 | 607 | 4 726 | 10 | 1 |
| 3 pozíció, korreláció ≤ 0,75 | 0 | 2 | 645 | 4 689 | 0 | 0 |
| 3 pozíció, korreláció ≤ 0,5 | 0 | 116 | 713 | 4 509 | 0 | 0 |
| 3 pozíció, mindkét korlát (0,75) | 0 | 0 | 607 | 4 726 | 10 | 1 |
| 5 pozíció | 0 | 0 | 851 | 4 444 | 0 | 0 |
| 5 pozíció, mindkét korlát (0,75) | 0 | 8 | 950 | 3 990 | 341 | 1 |

## Nyitási rés: a döntés napi zárótól a másnapi nyitóig

| Kör | Jelölt | Hiányzó ár | Átlag | 5% / medián / 95% | 5%-nál nagyobb emelkedés | 5%-nál nagyobb esés |
|---|---|---|---|---|---|---|
| szűk | 1323 | 0 | +0,7% | -4,5% / +0,4% / +6,4% | 9,4% | 3,2% |
| széles | 5418 | 0 | +0,4% | -4,1% / +0,3% / +5,1% | 5,2% | 2,9% |

A célár a tényleges nyitóárból számolódik, ezért a rés nem veszi el a célt, csak a vételárat mozdítja el a tervezettől.

## Hiányzó árak

| Kör | Meghiúsult belépés | Hiányzó záróár tartás közben (nap) | A minta végén még nyitott, nem beragadt pozíció |
|---|---|---|---|
| szűk kör, 1 pozíció | 0 | 0 | 1 |
| széles kör, 1 pozíció | 0 | 0 | 0 |

A minta mai NASDAQ-cégekből áll, a csődbe ment papírok hiányoznak. A nulla közeli szám ezért nem bizonyítja, hogy élesben sem marad be pozíció.

## Költségérzékenység, 1 pozíció

A célár nettó +10%, ezért a nagyobb költség magasabb eladási árat követel. A csúszás vételkor és lejáratkor rontja az árat, a célár limitáras. Itt a számlán mindig van pénz a következő ügyletre, ezért a sor nem szakad meg egy veszteség után, és csak a költség hatása látszik.

### Szűk kör

| Költség | Szükséges bruttó emelkedés | Lezárt ügylet | Célárat elérte | Nettó átlag | Legrosszabb | Nettó hozamok összege | Átlagos tartás a lezártaknál (tőzsdenap) |
|---|---|---|---|---|---|---|---|
| a program díja: 0,45%, legalább 7 USD | +11,0% | 19 (+1 nyitott) | 19 | +10,0% | +10,0% | +190,0% | 29 |
| díj nélkül | +10,0% | 20 (+1 nyitott) | 20 | +10,0% | +10,0% | +200,0% | 26 |
| dupla díj: 0,9%, legalább 14 USD | +12,0% | 17 (+1 nyitott) | 17 | +10,0% | +10,0% | +170,0% | 33 |
| csúszás 0,1% | +11,0% | 19 (+1 nyitott) | 19 | +10,0% | +10,0% | +190,0% | 29 |
| csúszás 0,25% | +11,0% | 19 (+1 nyitott) | 19 | +10,0% | +10,0% | +190,0% | 29 |
| csúszás 0,5% | +11,0% | 18 (+1 nyitott) | 18 | +10,0% | +10,0% | +180,0% | 31 |
| csúszás 1% | +11,0% | 17 (+1 nyitott) | 17 | +10,0% | +10,0% | +170,0% | 33 |
| csúszás 2% | +11,0% | 15 (+1 nyitott) | 15 | +10,0% | +10,0% | +150,0% | 41 |
| 500 USD pozíció | +12,9% | 17 (+1 nyitott) | 17 | +10,0% | +10,0% | +170,0% | 35 |
| 10 000 USD pozíció | +11,0% | 19 (+1 nyitott) | 19 | +10,0% | +10,0% | +190,0% | 29 |
| dupla díj és 1% csúszás | +12,0% | 16 (+1 nyitott) | 16 | +10,0% | +10,0% | +160,0% | 38 |

### Széles kör

| Költség | Szükséges bruttó emelkedés | Lezárt ügylet | Célárat elérte | Nettó átlag | Legrosszabb | Nettó hozamok összege | Átlagos tartás a lezártaknál (tőzsdenap) |
|---|---|---|---|---|---|---|---|
| a program díja: 0,45%, legalább 7 USD | +11,0% | 27 (+1 nyitott) | 23 | +3,4% | -60,7% | +92,4% | 40 |
| díj nélkül | +10,0% | 26 (+1 nyitott) | 23 | +5,0% | -60,1% | +129,3% | 37 |
| dupla díj: 0,9%, legalább 14 USD | +12,0% | 27 (+1 nyitott) | 23 | +3,3% | -61,2% | +89,8% | 41 |
| csúszás 0,1% | +11,0% | 27 (+1 nyitott) | 23 | +3,4% | -60,7% | +91,9% | 40 |
| csúszás 0,25% | +11,0% | 28 (+1 nyitott) | 24 | +3,6% | -60,9% | +101,1% | 38 |
| csúszás 0,5% | +11,0% | 28 (+1 nyitott) | 24 | +3,6% | -61,0% | +99,8% | 38 |
| csúszás 1% | +11,0% | 27 (+1 nyitott) | 23 | +3,2% | -61,4% | +87,2% | 41 |
| csúszás 2% | +11,0% | 24 (+1 nyitott) | 22 | +4,8% | -62,2% | +114,8% | 41 |
| 500 USD pozíció | +12,9% | 24 (+1 nyitott) | 22 | +4,8% | -62,1% | +115,7% | 41 |
| 10 000 USD pozíció | +11,0% | 27 (+1 nyitott) | 23 | +3,4% | -60,5% | +92,7% | 40 |
| dupla díj és 1% csúszás | +12,0% | 24 (+1 nyitott) | 22 | +4,8% | -62,0% | +115,6% | 41 |
