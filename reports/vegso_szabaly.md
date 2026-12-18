# A végleges vételi szabály (#42)

Készíti: `python research/final_rule.py`. A vizsgált jelölteket és az elfogadás feltételét a mérés előtt rögzítettük a #42-ben. Fejlesztési minta: a 2026-12-18 előtt lezárult jeles napi esetek (1998–2026). Az ismeretlen kimenet sikertelennek számít.

**(a) Nagy és erős jelöltek** (rang ≥ 0,7, cégérték ≥ 2 Mrd USD): 5 300 eset, sikertelen 6,1%.

| Jelölt | Kizárt eset | Kizártak sikertelen | Megtartottak sikertelen | Különbség a mostanihoz (95%) | Elvesztett ajánlási nap | Egyszerre egy cég: ügylet, bukó, átlagos nettó | Elfogadva |
|---|---|---|---|---|---|---|---|
| nincs kizárás (`FROZEN`) | 0 | – | 6,1% | – | – | 19, 0, 10,0% | – |
| K1: visszavont beszámoló (4.02), 252 nap | 16 | 0,0% | 6,2% | +0,0 (+0,0 – +0,2) | 0,0% | 19, 0, 10,0% | nem |
| K2: részvénykibocsátási dokumentum, 63 nap | 719 | 7,4% | 5,9% | -0,2 (-0,4 – +0,9) | 6,2% | 19, 0, 10,0% | nem |
| K3: „weak” piaci állapot (#37) | 487 | 8,8% | 5,9% | -0,3 (-3,3 – +1,3) | 16,7% | 16, 0, 10,0% | nem |

Elfogadás: a különbség és a 95%-os felső határa is 0 alatt, legfeljebb 20,0% elvesztett ajánlási nap, és nem nő a bukók száma az egymás utáni sorban.

## Döntés

**Egyik jelölt sem felelt meg, ezért a végleges szabály a `FROZEN` változatlanul** (azonosító `29253c62bf2a…`). A modellbecslés nem választ: a #41 szerint a célár-becslés nem rangsorol, a veszteségbecslés sem. A #44 ezzel a szabállyal indul.

**Kalibráció:** a végleges szabály nem ad modellbecslést, csak választ. A választásai a fejlesztési mintán mind elérték a célt, de ez torzított, mert a 3 éves szűrőt ezen a mintán választottuk. Az egyetlen független adat a #12 NYSE-próbája: 12/14 ügylet érte el a célt, a 95%-os alsó határ 61,5%, vagyis a 90%-os cél nem igazolt. Ezt a programnak továbbra is ki kell írnia.

**Rögzítés a végső teszt előtt:** a szabály beállításai a `validation.holdout.FROZEN`-ben vannak, azonosítójuk `FROZEN_ID`. A napi futás (`paper.runner`) ettől eltérő beállítással nem indul. A #44 előretekintő ablakát a #42 beolvasztó commitjára kell kiszámítani (`validation.prospective.freeze(sha, időpont)`).
