# Kalibrálás külön időablakban (#41)

Futtatás: `python -m research.calibration_audit data/training-v1` a #33 és #34 bemeneteivel.
A #34 logisztikus modelljét két eseményre külön tanítjuk. A második a −20% célár előtti elérésének alapmodellje, a #36 bővítése nélkül.
A tesztévet megelőző két évben induló, addig lezárt eseteken Platt-kalibrálást végzünk. A tanítás csak ennél korábban lezárt eseteket használ.
A #33 történelmi részvénylistája közelítés. Ez fejlesztési mérés az összes szűrt jelöltön, a végső tesztminta érintetlen marad.
Ha a célár és a veszteséghatár érintési sorrendje eldönthetetlen, az eset csak az összesített darabszámban szerepel. Mindkét modell tanításából, kalibrálásából és értékeléséből kiesik.
A sávok balról zártak, 100% is beleszámít. Az utolsó sor összesítés. A becslés és a tény az értékelhető esetekre vonatkozik.
A 95%-os tartomány 4000 epizódonkénti újramintázásból származik. Két epizód vagy kétféle kimenet hiányában nem közlünk tartományt.

## target

2016-01-07 – 2026-04-07. Brier előtte 0.09486, utána 0.09488. A kisebb érték jobb.

A legalább 90%-os becslésű jelöltek találati aránya (89.18%) ezen a mintán nem magasabb a többiekénél (92.81%).

| Sáv | Összes | Értékelhető | Epizód | Becslés | Tény | 95% |
|---|---:|---:|---:|---:|---:|---|
| 0%–20% | 0 | 0 | 0 | – | – | – |
| 20%–40% | 2 | 2 | 1 | 32.29% | 100.00% | – |
| 40%–60% | 37 | 37 | 2 | 53.69% | 97.30% | 90.00% – 100.00% |
| 60%–80% | 1402 | 1350 | 11 | 75.63% | 87.04% | 81.25% – 99.40% |
| 80%–90% | 21973 | 21775 | 18 | 84.66% | 93.16% | 89.17% – 95.41% |
| 90%–95% | 66191 | 66113 | 17 | 93.33% | 86.19% | 81.05% – 91.16% |
| 95%–100% | 45616 | 45561 | 17 | 97.60% | 93.52% | 87.77% – 95.59% |
| 90%–100% | 111807 | 111674 | 17 | 95.07% | 89.18% | 82.25% – 92.93% |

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
