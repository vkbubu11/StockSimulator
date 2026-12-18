# Csődkockázat a beadott pénzügyi számokból

Készíti: `python research/distress_data.py`, majd `python research/distress_report.py`. Forrás: SEC companyfacts (minden XBRL-beadó, a megszűntek is) és 8-K bejelentések 1.03-as tétellel.

**Esemény:** 1.03-as 8-K a döntés utáni 182 napban. **Ismeretlen:** nincs ilyen bejelentés, de a cég a következő évben semmilyen számot nem adott be. Döntés: a negyedéves számok első beadása utáni nap. Tesztévek 2014–, évente csak korábban lezárult sorokból tanulva.

374 974 döntés, 13 785 cég; csődbejelentés a 6 hónapban: 1127, ismeretlen kimenet: 37 351 (10,0%).

**Következtetés** (kézzel írt, a 2026-12-18-i futás alapján)

1. **Hat hónapos csőd ritka:** a legalább 2 milliárd dolláros eszközű cégeknél a döntések kb. 0,2%-át követte csődbejelentés.
2. **Pénzügyi számokból csak zajosan jelezhető előre.** Az egyszerű szabály (negatív saját tőke vagy két negyedévnél rövidebb készpénz-kifutás) a csődök kb. felét előre jelzi, de a riasztások 98%-a téves. A logisztikus regresszió ugyanennyi riasztással nem jobb; a legkockázatosabb 1% a nagy cégeknél a csődök ötödét fogja meg, 96%-os téves riasztással.
3. **A programnak ezért nem önálló kizáró szabály, hanem kiegészítő jelző lehet** a #36 veszteségmodelljében; ott kell mérni, hogy a −20%-os esések közül mennyit szűr ki, és hány nyertest veszít.
4. **Korlátok:** az 1.03-as 8-K-t leányvállalatok és alapok is beadják; csak XBRL-beadók szerepelnek (kb. 2009 óta); a csendben megszűnt cégek (10%) ismeretlenek, ezek egy része nem jelentett csődöt is takarhat.

## Minden cég

295 933 döntés, 994 csődbejelentés (0,4% az ismert kimenetűek között).

| Módszer | Riasztás | Felismert csőd | Téves riasztás |
|---|---|---|---|
| egyszerű szabály: negatív tőke vagy < 2 negyedévnyi készpénz | 59 024 | 64,0% (636 / 994) | 98,9% |
| logisztikus regresszió, ugyanannyi riasztással | 54 617 | 63,3% (629 / 994) | 98,8% |
| logisztikus regresszió, a legkockázatosabb 1% | 1 899 | 3,8% (38 / 994) | 98,0% |

## Legalább 500 millió USD eszköz

138 612 döntés, 366 csődbejelentés (0,3% az ismert kimenetűek között).

| Módszer | Riasztás | Felismert csőd | Téves riasztás |
|---|---|---|---|
| egyszerű szabály: negatív tőke vagy < 2 negyedévnyi készpénz | 7 768 | 53,3% (195 / 366) | 97,5% |
| logisztikus regresszió, ugyanannyi riasztással | 7 393 | 49,5% (181 / 366) | 97,6% |
| logisztikus regresszió, a legkockázatosabb 1% | 1 099 | 16,9% (62 / 366) | 94,4% |

## Legalább 2 milliárd USD eszköz

86 426 döntés, 163 csődbejelentés (0,2% az ismert kimenetűek között).

| Módszer | Riasztás | Felismert csőd | Téves riasztás |
|---|---|---|---|
| egyszerű szabály: negatív tőke vagy < 2 negyedévnyi készpénz | 4 130 | 49,1% (80 / 163) | 98,1% |
| logisztikus regresszió, ugyanannyi riasztással | 4 032 | 49,1% (80 / 163) | 98,0% |
| logisztikus regresszió, a legkockázatosabb 1% | 793 | 21,5% (35 / 163) | 95,6% |
