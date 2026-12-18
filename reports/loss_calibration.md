# A bővített veszteségmodellek kalibrálása (#36, #41)

Futtatás a #36 bemeneteivel: `python -m research.loss_calibration`.
A célár vagy lejárat előtti legalább 20%-os esést vizsgáljuk. A napi rangok csak bemenetek.
A #36 teljes tanítómintáját használjuk. A tesztév előtti két év lezárt jeles napi esetein Platt-kalibrálást végzünk.
Csak jeles napokon mérünk. Az ismeretlen és eldönthetetlen esetek csak a lefedettségben számítanak.
A 95%-os tartomány 4000 epizódonkénti újramintázásból készül. Az utolsó sor a legalább 90%-os veszteségbecsléseket összesíti.
A minta eltér a #33 jelöltjeitől, ezért a két riport Brier-értékei közvetlenül nem összehasonlíthatók.

## logisztikus regresszió

2018-02-05 – 2026-04-07. Brier előtte 0.18199, utána 0.18296. A kisebb érték jobb.

| Sáv | Összes | Értékelhető | Epizód | Becslés | Tény | 95% |
|---|---:|---:|---:|---:|---:|---|
| 0%–20% | 106554 | 106533 | 12 | 13.01% | 22.69% | 17.31% – 31.91% |
| 20%–40% | 23776 | 23772 | 18 | 27.57% | 22.81% | 16.89% – 33.16% |
| 40%–60% | 128 | 128 | 3 | 40.92% | 21.88% | 0.00% – 23.85% |
| 60%–80% | 0 | 0 | 0 | – | – | – |
| 80%–90% | 0 | 0 | 0 | – | – | – |
| 90%–95% | 0 | 0 | 0 | – | – | – |
| 95%–100% | 0 | 0 | 0 | – | – | – |
| 90%–100% | 0 | 0 | 0 | – | – | – |

## döntési fák (GBM)

2018-02-05 – 2026-04-07. Brier előtte 0.19400, utána 0.18207. A kisebb érték jobb.

| Sáv | Összes | Értékelhető | Epizód | Becslés | Tény | 95% |
|---|---:|---:|---:|---:|---:|---|
| 0%–20% | 110515 | 110490 | 12 | 13.81% | 23.22% | 17.45% – 32.59% |
| 20%–40% | 19943 | 19943 | 17 | 28.55% | 19.90% | 15.69% – 29.72% |
| 40%–60% | 0 | 0 | 0 | – | – | – |
| 60%–80% | 0 | 0 | 0 | – | – | – |
| 80%–90% | 0 | 0 | 0 | – | – | – |
| 90%–95% | 0 | 0 | 0 | – | – | – |
| 95%–100% | 0 | 0 | 0 | – | – | – |
| 90%–100% | 0 | 0 | 0 | – | – | – |

## Értelmezés

[Opus 5.5 összesített futása](https://github.com/vkbubu11/StockSimulator/pull/57#issuecomment-7836353731) a `d8cf0e8` verzión. Mindkét modellnél 130 458 jelöltből 130 433 értékelhető. A kalibrálás a fáknál javította a Brier-pontszámot, de a 20% alatti becsléseknél gyakoribb volt a nagy esés, mint a 20–40%-os sávban. A logisztikus modell két legnépesebb sávjában közel azonos volt az arány. A mérés alapján egyik becslést sem javasoljuk önálló kizárási küszöbnek.
