# Csődkockázat a beadott pénzügyi számokból

Készíti: `python research/distress_data.py`, majd `python research/distress_report.py`. Forrás: SEC companyfacts (minden XBRL-beadó, a megszűntek is) és 8-K bejelentések 1.03-as tétellel.

**Esemény:** 1.03-as 8-K a döntés utáni napoktól hat naptári hónapon belül. **Ismeretlen:** nincs ilyen bejelentés, de a cég a következő évben semmilyen számot nem adott be. Döntés: a negyedéves számok első beadása utáni nap. Tesztévek 2014–, évente csak korábban lezárult sorokból tanulva.

374 974 döntés, 13 785 cég; csődbejelentés a 6 hónapban: 1128, ismeretlen kimenet: 9 029 (2,4%).

**Következtetés** (kézzel írt, a 2026-12-18-i futás alapján)

1. **Hat hónapos csőd ritka:** a legalább 2 milliárd dolláros eszközű cégeknél a döntések kb. 0,2%-át követte csődbejelentés.
2. **Pénzügyi számokból csak zajosan jelezhető előre.** Az egyszerű szabály (negatív saját tőke vagy két negyedévnél rövidebb készpénz-kifutás) a csődök kb. felét előre jelzi, de a riasztások 98%-a téves. A logisztikus regresszió ugyanennyi riasztással nem jobb; a legkockázatosabb 1% a nagy cégeknél a csődök ötödét fogja meg, 96%-os téves riasztással.
3. **A programnak ezért nem önálló kizáró szabály, hanem kiegészítő jelző lehet** a #36 veszteségmodelljében; ott kell mérni, hogy a −20%-os esések közül mennyit szűr ki, és hány nyertest veszít.
4. **Korlátok:** az 1.03-as 8-K-t leányvállalatok és alapok is beadják; csak XBRL-beadók szerepelnek (kb. 2009 óta); a csendben megszűnt cégek (2,4%) ismeretlenek, ezek egy része nem jelentett csődöt is takarhat.

## Minden cég

295 933 döntés, 993 csődbejelentés (0,3% az ismert kimenetűek között).

| Módszer | Riasztás | Felismert csőd | Téves riasztás |
|---|---|---|---|
| egyszerű szabály: negatív tőke vagy < 2 negyedévnyi készpénz | 68 509 | 64,0% (636 / 993) | 99,1% |
| logisztikus regresszió, ugyanannyi riasztással | 67 351 | 66,1% (656 / 993) | 99,0% |
| logisztikus regresszió, a legkockázatosabb 1% | 2 647 | 3,9% (39 / 993) | 98,5% |

## Legalább 500 millió USD eszköz

138 612 döntés, 363 csődbejelentés (0,3% az ismert kimenetűek között).

| Módszer | Riasztás | Felismert csőd | Téves riasztás |
|---|---|---|---|
| egyszerű szabály: negatív tőke vagy < 2 negyedévnyi készpénz | 8 625 | 53,2% (193 / 363) | 97,8% |
| logisztikus regresszió, ugyanannyi riasztással | 8 574 | 51,0% (185 / 363) | 97,8% |
| logisztikus regresszió, a legkockázatosabb 1% | 1 329 | 17,6% (64 / 363) | 95,2% |

## Legalább 2 milliárd USD eszköz

86 426 döntés, 163 csődbejelentés (0,2% az ismert kimenetűek között).

| Módszer | Riasztás | Felismert csőd | Téves riasztás |
|---|---|---|---|
| egyszerű szabály: negatív tőke vagy < 2 negyedévnyi készpénz | 4 460 | 49,1% (80 / 163) | 98,2% |
| logisztikus regresszió, ugyanannyi riasztással | 4 456 | 50,3% (82 / 163) | 98,2% |
| logisztikus regresszió, a legkockázatosabb 1% | 849 | 21,5% (35 / 163) | 95,9% |
