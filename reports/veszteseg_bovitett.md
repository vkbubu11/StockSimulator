# Nagy esés a célár előtt: a modell bővítése csődkockázati jelekkel

Készíti: `python research/downside_cases.py`, majd `python research/loss_extended.py`. Esemény: a vételártól legalább 20%-os esés a nettó +10%-os célár vagy a 6 hónapos határidő előtt; az azonos napi kettős érintés (`ambiguous`) sem tanítópélda, sem kimenet. Az árfolyamrés kezelése a #8 `observe` / #5 `evaluate_trade` szerint. Tesztévek 2017–2026, a #4 időrendi felosztásával.

**A bővítés:** negatív saját tőke és a készpénz-kifutás negyedévekben (#32), a SEC-beadás utáni naptól. A nagy és erős cégek 100,0%-ánál ismert.

## Széles kör, jeles napok

130 458 jelölt, ebből −20% előbb: 22,7%.

| Modell | Lefedettség | Veszteség a megtartottak közt | Kiszűrt veszteség / elvesztett nyertes a régihez képest | Különbség a régihez (95%) |
|---|---|---|---|---|
| régi (#7, logisztikus) | 75,0% | 21,7% | – | – |
| bővített, logisztikus | 75,0% | 21,6% | +37 / -40 | -0,0 (-0,2 – +0,1) |
| bővített, döntési fák | 75,0% | 22,5% | -821 / +742 | +0,8 (+0,1 – +1,3) |
| régi (#7, logisztikus) | 50,0% | 20,6% | – | – |
| bővített, logisztikus | 50,0% | 20,6% | +6 / -9 | -0,0 (-0,1 – +0,2) |
| bővített, döntési fák | 50,0% | 22,2% | -989 / +936 | +1,5 (+0,3 – +2,2) |

**Csak a #32 egyszerű szabálya** (különbség a többi jelölthöz, epizódonkénti 95%-os határral):

| Ág | Jelölt | −20% előbb | Különbség | Nem érte el a célt | Különbség |
|---|---|---|---|---|---|
| negatív tőke vagy < 2 negyedévnyi készpénz | 9673 | 24,7% | +2,1 (-1,7 – +3,8) | 10,8% | -1,4 (-5,3 – +0,4) |
| csak negatív saját tőke | 7824 | 24,4% | +1,8 (-1,4 – +3,5) | 10,8% | -1,4 (-5,3 – +0,3) |
| csak < 2 negyedévnyi készpénz | 2316 | 26,2% | +3,5 (-3,2 – +8,4) | 10,8% | -1,3 (-5,5 – +1,9) |

## Nagy és erős cégek, jeles napok

5 261 jelölt, ebből −20% előbb: 13,1%.

| Modell | Lefedettség | Veszteség a megtartottak közt | Kiszűrt veszteség / elvesztett nyertes a régihez képest | Különbség a régihez (95%) |
|---|---|---|---|---|
| régi (#7, logisztikus) | 75,0% | 13,5% | – | – |
| bővített, logisztikus | 75,0% | 13,3% | +8 / -8 | -0,2 (-0,9 – +0,3) |
| bővített, döntési fák | 75,0% | 13,6% | -3 / +11 | +0,1 (-1,0 – +0,8) |
| régi (#7, logisztikus) | 50,0% | 13,3% | – | – |
| bővített, logisztikus | 50,0% | 12,3% | +26 / -33 | -1,0 (-1,2 – +0,0) |
| bővített, döntési fák | 50,0% | 14,2% | -23 / +33 | +0,9 (-3,3 – +1,7) |

**Csak a #32 egyszerű szabálya** (különbség a többi jelölthöz, epizódonkénti 95%-os határral):

| Ág | Jelölt | −20% előbb | Különbség | Nem érte el a célt | Különbség |
|---|---|---|---|---|---|
| negatív tőke vagy < 2 negyedévnyi készpénz | 290 | 21,0% | +8,4 (+0,7 – +54,7) | 3,8% | -2,5 (-6,5 – +18,0) |
| csak negatív saját tőke | 290 | 21,0% | +8,4 (+0,7 – +54,7) | 3,8% | -2,5 (-6,5 – +18,0) |

## Nagy és erős cégek, jeles napok, 2021–2026

1 205 jelölt, ebből −20% előbb: 17,8%.

| Modell | Lefedettség | Veszteség a megtartottak közt | Kiszűrt veszteség / elvesztett nyertes a régihez képest | Különbség a régihez (95%) |
|---|---|---|---|---|
| régi (#7, logisztikus) | 75,0% | 18,8% | – | – |
| bővített, logisztikus | 75,0% | 18,6% | +1 / -1 | -0,1 (-1,7 – +0,5) |
| bővített, döntési fák | 75,0% | 18,9% | -1 / +1 | +0,1 (-2,1 – +1,3) |
| régi (#7, logisztikus) | 50,0% | 20,8% | – | – |
| bővített, logisztikus | 50,0% | 20,6% | +1 / -1 | -0,2 (-0,4 – +0,0) |
| bővített, döntési fák | 50,0% | 19,6% | +7 / -7 | -1,2 (-5,9 – +2,4) |

**Csak a #32 egyszerű szabálya** (különbség a többi jelölthöz, epizódonkénti 95%-os határral):

| Ág | Jelölt | −20% előbb | Különbség | Nem érte el a célt | Különbség |
|---|---|---|---|---|---|
| negatív tőke vagy < 2 negyedévnyi készpénz | 57 | 52,6% | +36,5 (+0,1 – +88,8) | 19,3% | +12,5 (-8,5 – +19,1) |
| csak negatív saját tőke | 57 | 52,6% | +36,5 (+0,1 – +88,8) | 19,3% | +12,5 (-8,5 – +19,1) |

**Következtetés** (kézzel írt, a 2026-12-18-i futás alapján)

1. **A csődkockázati jelek a modellt nem javítják bizonyíthatóan.** Azonos lefedettségnél a megtartottak vesztesége ±1 ponton belül marad, a hibahatárok átlógnak a nullán; a fák a széles körben inkább rontanak.
2. **A nagy és erős cégeknél a szabály csak negatív saját tőkét talál** (jellemzően részvény-visszavásárlás miatt, kevés készpénzű jelölt ott nincs). Ezeknél gyakoribb az átmeneti −20%-os esés (21,0% a 12,6% helyett; 2021–2026-ban 57 esetből 52,6%), de a hibahatár nagyon széles, és a végleges kudarc 2013–2026-ban nem gyakoribb (3,8%); 2021–2026-ban 19,3%, de ott is átlóg a hibahatár a nullán. Csődjelnek ez nem tekinthető.
3. **Mindez ugyanezen adatok átnézése után derült ki.** Kizáró szabály csak akkor lehet belőle, ha a #42-ben előre rögzítve, időrendben is megáll, és a #44 érintetlen mintáján is.

**A bővített logisztikus modell új súlyai** (napi rangsor; pozitív = kockázatosabb): neg_equity -0,14, runway +0,16.

A „kiszűrt veszteség / elvesztett nyertes” nettó szám: a régi modellhez képest ennyivel kevesebb nagy esés és ennyivel kevesebb, esés nélkül célba ért eset maradt a megtartottak között, azonos lefedettségnél.
