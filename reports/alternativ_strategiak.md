# Lendület és visszarendeződés a mostani szabály ellen (#38)

Készíti: `python research/alt_strategies.py`. A változatokat és a keretet a mérés előtt rögzítettük a #38-ban; mást nem próbáltunk.

Egyszerre egy cég a teljes összeggel (2000 USD-ról kamatos kamattal), díj 0,45%, legalább 7 USD vételkor és eladáskor. Vétel a következő nyitáskor, kiszállás nettó +10%-nál vagy 6 hónap után. Belépés 2013-01-02 és 2026-06-11 között, értékelés 2013-01-02 – 2026-12-15. Cégkör: ár ≥ 1 USD, 20 napos forgalom ≥ 1M USD, cégérték ≥ 2 Mrd USD. Az ismeretlen kimenet bukónak számít, és a határidejéig leköti a pénzt.

| Változat | Ügylet | Elérte a célt | Bukó (ebből ismeretlen) | Teljes nettó hozam | Évente | Legnagyobb visszaesés | Tőkekihasználtság |
|---|---|---|---|---|---|---|---|
| S0: a mostani szabály (`FROZEN`) | 19 | 100,0% | 0 (0) | 511,6% | 13,9% | -56,8% | 15,5% |
| M1: lendület: legnagyobb 12−1 havi hozam | 73 | 80,8% | 14 (0) | -36,6% | -3,2% | -89,5% | 97,3% |
| M2: lendület: legnagyobb 6 havi hozam | 72 | 79,2% | 15 (0) | -65,8% | -7,4% | -94,1% | 98,9% |
| R1: visszarendeződés: legnagyobb 1 havi esés | 71 | 78,9% | 15 (0) | -94,9% | -19,3% | -99,3% | 96,0% |
| R2: visszarendeződés: legnagyobb 5 napos esés | 53 | 71,7% | 15 (0) | -97,3% | -22,8% | -99,2% | 97,0% |
| SPY: vétel és tartás | – | – | – | 373,4% | 11,8% | -34,1% | 100,0% |

A visszaesés napi záróáron mért legnagyobb csökkenés a korábbi csúcshoz képest, a nyitott ügylet eladási díja nélkül. A NASDAQ-lista a mai és a #33 szerinti közelítés, ezért a kivezetett cégek hiánya minden cégválasztó változatot egyformán szépít.

**Következtetés** (kézzel írt, a 2026-12-18-i futás alapján)

1. **A lendület és a visszarendeződés egy céggel veszteséges:** mind a négy változat 14–15 bukót adott 53–73 ügyletből, a bukók átlagosan kb. 33%-ot vesztettek, a pénz 37–97%-a elfogyott. A 6 hónapos tartás után eladott bukó elviszi sok +10%-os nyereség hasznát.
2. **A mostani szabály ezen a mintán a legjobb** (évente 13,9% a SPY 11,8%-ával szemben, a pénz csak a napok 15,5%-án van cégben), de nagyobb a visszaesése (−56,8% a −34,1%-kal szemben), és a 3 éves szűrőt ezen a mintán választottuk. A független NYSE-próbán (#12) nem igazolódott.
3. **Nincs jelölt a #44 elé:** egyik változat sem ad több nettó hozamot a mostani szabálynál és a SPY-nál. A program vételi szabálya nem változik.
