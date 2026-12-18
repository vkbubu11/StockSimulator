# Lendület és visszarendeződés a mostani szabály ellen (#38)

Készíti: `python research/alt_strategies.py`. A változatokat és a keretet a mérés előtt rögzítettük a #38-ban; mást nem próbáltunk.

Egyszerre egy cég a teljes összeggel (2000 USD-ról kamatos kamattal), díj 0,45%, legalább 7 USD vételkor és eladáskor; minden vétel a ténylegesen befektethető összeggel számol, így a nettó célár és a minimumdíj a pénzzel együtt változik. Vétel a következő nyitáskor, kiszállás nettó +10%-nál vagy 6 hónap után. Belépés 2013-01-02 és 2026-06-11 között, értékelés 2013-01-02 – 2026-12-15. Cégkör: ár ≥ 1 USD, 20 napos forgalom ≥ 1M USD, cégérték ≥ 2 Mrd USD. Az ismeretlen kimenet bukónak számít, és a határidejéig leköti a pénzt.

| Változat | Ügylet | Elérte a célt | Bukó (ebből ismeretlen) | Teljes nettó hozam | Évente | Legnagyobb visszaesés | Tőkekihasználtság |
|---|---|---|---|---|---|---|---|
| S0: a mostani szabály (`FROZEN`) | 19 | 100,0% | 0 (0) | 511,6% | 13,9% | -56,8% | 15,5% |
| M1: lendület: legnagyobb 12−1 havi hozam | 60 | 75,0% | 15 (0) | -91,2% | -16,0% | -97,6% | 97,4% |
| M2: lendület: legnagyobb 6 havi hozam | 71 | 78,9% | 15 (0) | -67,9% | -7,8% | -94,4% | 98,9% |
| R1: visszarendeződés: legnagyobb 1 havi esés | 73 | 79,5% | 15 (0) | -54,4% | -5,5% | -93,1% | 96,0% |
| R2: visszarendeződés: legnagyobb 5 napos esés | 60 | 73,3% | 16 (1) | -79,4% | -10,7% | -96,4% | 99,6% |
| SPY: vétel és tartás | – | – | – | 373,4% | 11,8% | -34,1% | 100,0% |

A visszaesés napi záróáron mért legnagyobb csökkenés a korábbi csúcshoz képest, a nyitott ügylet eladási díja nélkül. A NASDAQ-lista a mai és a #33 szerinti közelítés, ezért a kivezetett cégek hiánya minden cégválasztó változatot egyformán szépít.

**Következtetés** (kézzel írt, a 2026-12-18-i futás alapján)

1. **A lendület és a visszarendeződés egy céggel veszteséges:** mind a négy változat 15–16 bukót adott 60–73 ügyletből, és a pénz 54–91%-a elveszett. A 6 hónapos tartás után eladott bukó elviszi sok +10%-os nyereség hasznát.
2. **A mostani szabály ezen a mintán a legjobb** (évente 13,9% a SPY 11,8%-ával szemben, a pénz csak a napok 15,5%-án van cégben), de nagyobb a visszaesése (−56,8% a −34,1%-kal szemben), és a 3 éves szűrőt ezen a mintán választottuk. A független NYSE-próbán (#12) nem igazolódott.
3. **Nincs jelölt a #44 elé:** egyik változat sem ad több nettó hozamot a mostani szabálynál és a SPY-nál. A program vételi szabálya nem változik.
