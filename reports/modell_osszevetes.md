# A nettó +10%-os cél: gépi modellek a mostani szabály ellen

Készíti: `python research/model_compare.py`, a #33 tanítómintájából. Csak jeles napok (VIX ≥ 24,5), volatilitás ≥ 80%, forgalom ≥ 1M USD. Tesztévek 2016–2026: minden év modellje csak a korábban lezárult esetekből tanul (`data_pipeline.training.splits`), a kalibráló blokk Platt-skálázással ad valószínűséget. A 2026-12-18 utáni időszakot nem érinti.

**Azonos ajánlásszám:** minden módszer ugyanazokon a napokon választ egy céget, amelyeken a mostani szabálynak volt jelöltje (240 nap).

| Módszer | Vétel | Ismeretlen | Elérte a célt | 95%-os határ | −20% előbb | Brier | Átlagos nettó | Bukós epizód (felső korlát) | Egyszerre egy cég: bukó, ismeretlennel / ügylet | Bukó-különbség a szabályhoz, azonos napokon (95%) |
|---|---|---|---|---|---|---|---|---|---|---|
| mostani szabály (3 éves szűrő, legerősebb cég) | 240 | 0 | 100,0% | 100,0% – 100,0% | 11,2% | – | 10,0% | 0 / 10 (25,9%) | 0 / 19 | – |
| logisztikus regresszió a teljes körből | 240 | 0 | 93,3% | 84,3% – 100,0% | 21,2% | 0,069 | 7,2% | 3 / 10 (60,7%) | 1 / 17 | +6,7 (+0,0 – +15,7) |
| döntési fák a teljes körből | 240 | 0 | 94,2% | 92,2% – 100,0% | 20,4% | 0,059 | 7,5% | 3 / 10 (60,7%) | 3 / 19 | +5,8 (+0,0 – +7,8) |
| logisztikus regresszió a nagy és erős cégek közül | 240 | 0 | 83,8% | 68,1% – 100,0% | 28,7% | 0,165 | 4,7% | 2 / 10 (50,7%) | 1 / 17 | +16,2 (+0,0 – +31,9) |
| döntési fák a nagy és erős cégek közül | 240 | 0 | 97,5% | 95,7% – 100,0% | 15,8% | 0,027 | 8,5% | 3 / 10 (60,7%) | 1 / 25 | +2,5 (+0,0 – +4,3) |

A még nyitott esetek (4 759; határidejük 2026-12-18 utáni) kimaradnak. Az ismeretlen kimenetű választás a választáskor benne van; az egymás utáni sorban bukónak számít, és a határidejéig leköti a pénzt.

**Kalibráció a teljes tesztkörben** (minden jelölt, nem csak a választott):

| Modell | Eset | Becsült átlag | Tényleges | Brier |
|---|---|---|---|---|
| logisztikus regresszió | 134 978 | 93,2% | 89,8% | 0,0948 |
| döntési fák | 134 978 | 92,5% | 89,8% | 0,0944 |

**Következtetés** (kézzel írt, a 2026-12-18-i futás alapján)

1. **Egyik modell sem jobb bizonyíthatóan a mostani szabálynál;** a legjobb (döntési fák a nagy és erős cégek közül) ugyanannyi vétellel 1 bukót adott 25 egymás utáni ügyletből, átlagosan 8,5%-ot a szabály 10,0%-ával szemben.
2. **A szabály itt előnyben van:** a 3 éves szűrőt ugyanezekből az évekből, a bukók ismeretében választottuk, a modellek viszont évente csak a múltból tanultak. A független NYSE-próbán (#12) a szabály maga sem igazolódott.
3. **A modellek valószínűsége közel kalibrált** (becsült 92–93%, tényleges 90%), de túl optimisták, és a különbségeket a jelöltek közt nem választják szét jobban, mint a fundamentális rangsor. A #41-ben ezért a kalibrációt külön kell kezelni.


**Futtatási beállítások:** {'logistic': {'C': 0.1, 'max_iter': 1000}, 'trees': {'max_iter': 200, 'learning_rate': 0.05, 'max_leaf_nodes': 15, 'min_samples_leaf': 400, 'l2_regularization': 10, 'random_state': 0}}. A mentett modell visszatöltése azonos becslést ad (ellenőrizve: `model_compare_trees.joblib`, a repóba nem kerül).
