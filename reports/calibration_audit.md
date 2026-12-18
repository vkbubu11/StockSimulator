# Kalibrálás külön időablakban (#41)

Futtatás: `python -m research.calibration_audit data/training-v1` a #33 és #34 bemeneteivel.
A #34 logisztikus modelljét két eseményre külön tanítjuk. A második a −20% célár előtti elérésének alapmodellje, a #36 bővítése nélkül.
A tesztévet megelőző két évben induló, addig lezárt eseteken Platt-kalibrálást végzünk. A tanítás csak ennél korábban lezárt eseteket használ.
A #33 történelmi részvénylistája közelítés. Ez fejlesztési mérés az összes szűrt jelöltön, a végső tesztminta érintetlen marad.
A sávok balról zártak, 100% is beleszámít. Az utolsó sor összesítés. A becslés és a tény az értékelhető esetekre vonatkozik.
A 95%-os tartomány 4000 epizódonkénti újramintázásból származik. Két epizód vagy kétféle kimenet hiányában nem közlünk tartományt.

## target

2016-01-07 – 2026-04-07. Brier előtte 0.09473, utána 0.09478. A kisebb érték jobb.

| Sáv | Összes | Értékelhető | Epizód | Becslés | Tény | 95% |
|---|---:|---:|---:|---:|---:|---|
| 0%–20% | 0 | 0 | 0 | – | – | – |
| 20%–40% | 2 | 2 | 1 | 30.34% | 100.00% | – |
| 40%–60% | 36 | 36 | 2 | 53.55% | 97.22% | 90.00% – 100.00% |
| 60%–80% | 1442 | 1396 | 11 | 75.61% | 87.11% | 81.66% – 99.22% |
| 80%–90% | 21982 | 21814 | 18 | 84.66% | 93.12% | 89.12% – 95.42% |
| 90%–95% | 66087 | 66082 | 17 | 93.34% | 86.21% | 81.07% – 91.16% |
| 95%–100% | 45672 | 45648 | 17 | 97.57% | 93.54% | 87.74% – 95.64% |
| 90%–100% | 111759 | 111730 | 17 | 95.07% | 89.20% | 82.27% – 92.96% |

## loss20

2016-01-07 – 2026-04-07. Brier előtte 0.19461, utána 0.19547. A kisebb érték jobb.

| Sáv | Összes | Értékelhető | Epizód | Becslés | Tény | 95% |
|---|---:|---:|---:|---:|---:|---|
| 0%–20% | 84408 | 84357 | 12 | 15.32% | 23.80% | 19.50% – 34.97% |
| 20%–40% | 50720 | 50395 | 23 | 25.42% | 28.02% | 22.59% – 34.11% |
| 40%–60% | 76 | 69 | 8 | 45.97% | 31.88% | 14.29% – 47.37% |
| 60%–80% | 17 | 17 | 2 | 63.54% | 64.71% | 0.00% – 73.33% |
| 80%–90% | 0 | 0 | 0 | – | – | – |
| 90%–95% | 0 | 0 | 0 | – | – | – |
| 95%–100% | 0 | 0 | 0 | – | – | – |
| 90%–100% | 0 | 0 | 0 | – | – | – |
