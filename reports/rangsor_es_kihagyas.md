# Melyik céget vegyük, és mikor ne vegyünk semmit?

Készíti: `python research/downside_cases.py`, `python research/ranking_sim.py`, `python research/ranking_report.py`. Definíciók: [docs/metrics.md](../docs/metrics.md).

Jeles napok, nagy és erős cégek, nettó +10% 6 naptári hónap alatt. Tesztévek 2017–2026, 398 jeles nap; minden becslés és küszöb csak korábban lezárult esetekből készült.

**Következtetés** (kézzel írt, a 2026-12-17-i futás alapján)

1. **A mostani szabály marad:** a 3 éves szűrőn átmenő legerősebb cég, és ha nincs ilyen, nincs vétel. A jeles napok kb. 60%-án volt mit venni; egyszerre egy céggel 19 ügyletből 0 bukott.
2. **Egyik modell küszöbe sem ad nála jobbat.** A szimulációnál és a logisztikus regressziónál a magasabb becsült esély nem jelentett biztosabb céget. A szimuláció eredménye csak feltáró, mert a súlyait a teljes múlton kalibráltuk.
3. **A TimesFM többletértéke hat hónapon nem bizonyított:** a javulás kicsi, és a hibahatára átlóg a nullán. Ez is feltáró eredmény.
4. **Korlát:** a 3 éves szűrőt utólag, a bukók ismeretében választottuk. Amikor a program évente, csak a múltból választhatott küszöböt, 21 ügyletből 3 bukott. A jövőbeli bukási arányt ezekből nem tudjuk megmondani; 19 ügyletnél a 95%-os felső korlát 14,6%.

## Melyik becslés a pontosabb?

Ugyanaz az 5 147 eset (153 cég, 19 epizód), tényleges célárelérés 93,9%.

| Becslés | Átlagos becsült esély | Brier | Különbség a csoportgyakorisághoz (95%) |
|---|---|---|---|
| csoportgyakoriság | 91,5% | 0,0594 | – |
| logisztikus regresszió | 88,5% | 0,0640 | +0,0046 (+0,0003 – +0,0387) |
| szimuláció (GARCH) † | 87,7% | 0,0621 | +0,0027 (+0,0014 – +0,0054) |
| szimuláció (TimesFM) † | 88,6% | 0,0610 | +0,0016 (+0,0012 – +0,0044) |

† Feltáró eredmény, nem tisztán időrendi: a szimuláció súlyait (`weights.json`) a teljes múlton, a tesztéveket is látva kalibráltuk. Ez a szimulációnak kedvez; jobb eredményt ezekből nem szabad bizonyítéknak venni.

**A TimesFM többletértéke a hat hónapos célon** (Brier TimesFM mínusz GARCH; negatív = a TimesFM jobb): -0,0011 (-0,0014 – +0,0001); csak 2023 óta, 403 eset: -0,0002 (-0,0004 – +0,0008).

### Becsült és tényleges arány

| Becslés | Sáv | Eset | Becsült | Tényleges |
|---|---|---|---|---|
| csoportgyakoriság | 85,0% – 90,0% | 1140 | 87,0% | 99,3% |
| csoportgyakoriság | 90,0% – 95,0% | 3814 | 92,5% | 92,1% |
| csoportgyakoriság | 95,0% – 100,0% | 193 | 99,1% | 99,5% |
| logisztikus regresszió | 0,0% – 80,0% | 249 | 69,8% | 98,4% |
| logisztikus regresszió | 80,0% – 85,0% | 24 | 82,5% | 95,8% |
| logisztikus regresszió | 85,0% – 90,0% | 4044 | 88,2% | 94,2% |
| logisztikus regresszió | 90,0% – 95,0% | 213 | 93,4% | 94,8% |
| logisztikus regresszió | 95,0% – 100,0% | 617 | 96,6% | 90,1% |
| szimuláció (GARCH) | 80,0% – 85,0% | 1 | 84,2% | 100,0% |
| szimuláció (GARCH) | 85,0% – 90,0% | 4055 | 86,3% | 94,3% |
| szimuláció (GARCH) | 90,0% – 95,0% | 1036 | 92,9% | 92,7% |
| szimuláció (GARCH) | 95,0% – 100,0% | 55 | 95,3% | 94,5% |
| szimuláció (TimesFM) | 85,0% – 90,0% | 4056 | 87,3% | 94,3% |
| szimuláció (TimesFM) | 90,0% – 95,0% | 969 | 93,1% | 92,9% |
| szimuláció (TimesFM) | 95,0% – 100,0% | 122 | 95,2% | 91,8% |

## Mi történik, ha csak a küszöb felett veszünk?

Naponta egy cég: a legnagyobb esélyű, ha eléri a küszöböt; különben nincs vétel. Az „egymás utáni ügylet” az egyszerre egy céges használat.

| Szabály | Küszöb | Jeles napok, amikor van vétel | Ismeretlen kimenet | Cég / epizód | Elérte a célt (95%) | Brier | Átlagos nettó | Egymás utáni ügylet: bukó / összes | Átlagos nettó / ügylet | Legnagyobb közbenső esés |
|---|---|---|---|---|---|---|---|---|---|---|
| a lista első cége, 3 éves szűrő nélkül | – | 97,0% | 0 | 29 / 19 | 95,1% (87,7% – 99,1%) | – | 8,4% | 4 / 26 | 3,2% | -67,9% |
| **mostani szabály** (3 éves szűrő, legerősebb cég) | – | 60,3% | 0 | 20 / 10 | 100,0% (100,0% – 100,0%) | – | 10,0% | 0 / 19 | 10,0% | -62,1% |
| csoportgyakoriság | 80,0% | 97,0% | 0 | 31 / 19 | 95,9% (89,4% – 99,2%) | 0,039 | 8,7% | 3 / 30 | 5,8% | -67,9% |
| csoportgyakoriság | 85,0% | 97,0% | 0 | 31 / 19 | 95,9% (89,4% – 99,2%) | 0,039 | 8,7% | 3 / 30 | 5,8% | -67,9% |
| csoportgyakoriság | 90,0% | 92,5% | 0 | 30 / 17 | 95,7% (88,6% – 99,2%) | 0,041 | 8,6% | 3 / 28 | 5,5% | -67,9% |
| csoportgyakoriság | 95,0% | 29,6% | 0 | 13 / 8 | 100,0% (100,0% – 100,0%) | 0,000 | 10,0% | 0 / 14 | 10,0% | -21,1% |
| csoportgyakoriság | évente, múltból választva* | 51,8% | 0 | 21 / 15 | 93,2% (84,1% – 99,1%) | 0,060 | 7,8% | 3 / 21 | 4,0% | -67,9% |
| logisztikus regresszió | 80,0% | 90,2% | 0 | 33 / 16 | 95,0% (88,9% – 98,7%) | 0,053 | 7,4% | 3 / 19 | 1,0% | -72,9% |
| logisztikus regresszió | 85,0% | 85,2% | 0 | 32 / 14 | 95,0% (88,6% – 98,6%) | 0,052 | 7,3% | 3 / 16 | -0,4% | -72,9% |
| logisztikus regresszió | 90,0% | 43,0% | 0 | 18 / 9 | 92,4% (86,2% – 98,6%) | 0,072 | 5,3% | 2 / 9 | -5,9% | -72,9% |
| logisztikus regresszió | 95,0% | 38,2% | 0 | 13 / 6 | 92,1% (85,7% – 99,0%) | 0,075 | 5,2% | 0 / 9 | 10,0% | -50,0% |
| logisztikus regresszió | évente, múltból választva* | 39,9% | 0 | 16 / 9 | 89,9% (78,8% – 96,6%) | 0,091 | 4,5% | 3 / 10 | -7,0% | -72,9% |

### Feltáró: ugyanez a szimulációval †

| Szabály | Küszöb | Jeles napok, amikor van vétel | Ismeretlen kimenet | Cég / epizód | Elérte a célt (95%) | Brier | Átlagos nettó | Egymás utáni ügylet: bukó / összes | Átlagos nettó / ügylet | Legnagyobb közbenső esés |
|---|---|---|---|---|---|---|---|---|---|---|
| szimuláció (GARCH) | 80,0% | 97,0% | 0 | 35 / 19 | 94,0% (88,1% – 97,8%) | 0,063 | 6,7% | 3 / 29 | 4,1% | -72,9% |
| szimuláció (GARCH) | 85,0% | 96,7% | 0 | 35 / 19 | 94,0% (88,1% – 97,8%) | 0,063 | 6,7% | 3 / 29 | 4,1% | -72,9% |
| szimuláció (GARCH) | 90,0% | 51,8% | 0 | 23 / 15 | 89,8% (83,2% – 95,3%) | 0,094 | 4,1% | 3 / 23 | 2,6% | -72,9% |
| szimuláció (GARCH) | 95,0% | 19,1% | 0 | 9 / 3 | 86,8% (73,9% – 100,0%) | 0,122 | -1,4% | 1 / 7 | -2,7% | -79,2% |
| szimuláció (GARCH) | évente, múltból választva* | 38,9% | 0 | 16 / 8 | 88,4% (82,9% – 92,9%) | 0,107 | 2,6% | 2 / 12 | -1,9% | -72,9% |
| szimuláció (TimesFM) | 80,0% | 97,0% | 0 | 31 / 19 | 95,6% (90,4% – 98,6%) | 0,048 | 8,6% | 3 / 27 | 5,3% | -71,2% |
| szimuláció (TimesFM) | 85,0% | 97,0% | 0 | 31 / 19 | 95,6% (90,4% – 98,6%) | 0,048 | 8,6% | 3 / 27 | 5,3% | -71,2% |
| szimuláció (TimesFM) | 90,0% | 51,8% | 0 | 19 / 15 | 92,7% (85,6% – 97,4%) | 0,068 | 7,6% | 3 / 21 | 4,0% | -71,2% |
| szimuláció (TimesFM) | 95,0% | 20,6% | 0 | 7 / 3 | 97,6% (95,0% – 100,0%) | 0,024 | 9,5% | 1 / 6 | 5,1% | -53,9% |
| szimuláció (TimesFM) | évente, múltból választva* | 44,0% | 0 | 14 / 10 | 91,4% (82,6% – 96,4%) | 0,078 | 7,2% | 3 / 15 | 1,6% | -71,2% |

Szimuláció nélküli jelölt (túl rövid ármúlt): 0 GARCH, 114 TimesFM; ezeket a szimulációs szabály nem választhatja.

\* A legkisebb küszöb, amelynél a korábban lezárult napi választások legalább 95%-a célba ért, legalább 20 napból; ha nincs ilyen, abban az évben nincs vétel.
