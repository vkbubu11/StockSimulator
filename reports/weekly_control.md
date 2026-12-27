# Heti jelzések egyenletessége (#79) – Claude helyi mérésének dokumentálása

**Forrás és állapot:** Claude [2026-12-25-i ellenőrzése a #98 PR-ban](https://github.com/vkbubu11/StockSimulator/pull/98#issuecomment-8073626688). Az alábbi számok a Claude által futtatott valódi történelmi adatok eredményei, nem új, Codex által megismételt mérés. A nyers helyi parquet-fájlok nem érhetők el a GitHubon. Az új futtató külön reprodukciós jelentést készít; pontos egyezéséhez Claude-nak meg kell adnia a tényleges naptárat, napi lefedettséget és a nem kerekített előzetes küszöböket.

Teszt: 2016-01-04 – 2026-06, 545 hét. A szabályváltozatokat és az „2013–2015” küszöböt 2016 előtti adat alapján választotta, a fix ág heti 2,5 jelzését célozva. A fix és az adaptív ág ugyanazokat az árakat, díjakat és következő nyitós belépést használja. Az adaptív ág heti maximum három jelzést ad; a harmadik jelzés küszöbe az előző, megfelelően lefedett hetekből származik.

| Szabály | Küszöb (kerekítve) | Ág | Jelzés | Heti átlag | 2–3/hét | Üres hét | Max. szünet (hét) | Célár elérése | Nettó átlag | Bruttó −40%-nál rosszabb |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Pullback(0,05) | 1,247 | fix | 2358 | 4,33 | 23,1% | 128 | 20 | 70,9% | +2,4% | 33 |
| Pullback(0,05) | 1,247 | adaptív | 1064 | 1,95 | 71,0% | 91 | 18 | 68,9% | +1,9% | 19 |
| Pullback(0,05) | 0 | fix | 5191 | 9,52 | 17,1% | 26 | 2 | 71,8% | +1,9% | 112 |
| Pullback(0,05) | 0 | adaptív | 1450 | 2,66 | 99,3% | 2 | 1 | 69,5% | +1,9% | 21 |
| Breakout(126; 1,5) | 1,974 | fix | 2159 | 3,96 | 27,3% | 89 | 4 | 68,4% | +1,7% | 36 |
| Breakout(126; 1,5) | 1,974 | adaptív | 1081 | 1,98 | 70,5% | 77 | 6 | 68,1% | +1,1% | 24 |
| Breakout(126; 1,5) | 1,5 | fix | 3330 | 6,11 | 20,2% | 54 | 4 | 68,8% | +1,6% | 63 |
| Breakout(126; 1,5) | 1,5 | adaptív | 1288 | 2,36 | 84,2% | 38 | 4 | 68,9% | +1,5% | 28 |

**Következtetés:** a heti darabszám szabályozása működik, de egyik változatnál sem igazolt a találati arány javulása. A #77 kapu mindegyik vizsgálatban hamis; a 95%-os intervallumok tartalmazzák a nullát a közölt ellenőrzés szerint. A visszaesés a két ág között nem hasonlítható össze: ugyanannyi hely mellett a tőkelekötés eltér. A súlyos veszteségek darabszáma is eltérő jelzésszám mellett értelmezendő.

A minta a fejlesztés során már felhasznált, ma is jegyzett társaságokra torzított adat (#31); ez nem a #44 szerinti független igazolás. Az éles szabályt, a fagyasztott mintát és az elszámolást nem módosítjuk. A #80 ellenőrzés előtt nincs élesítési javaslat.

## Reprodukálás a helyi adatokon

```bash
python -m research.run_weekly_control --coverage data/weekly_coverage.csv
```

Bemenet: `data/entry_cases.parquet`, `data/prices_all.parquet`.
A fedezettségi CSV formátuma `day,complete` (ISO dátum, `true` vagy `false`); legyen benne minden tőzsdenap, jelzés nélküliek és a követési időszak is. Ha nincs ilyen fájl, a `--coverage` elhagyható: ilyenkor az árfolyamindex csak ellenőrizetlen proxy, nem igazolt lefedettség. Pontos kalibrált küszöbök `--pullback-floor` és `--breakout-floor` kapcsolókkal adhatók meg. Az eredmény `reports/weekly_control_run.md` és ugyanilyen nevű JSON; a JSON a napi döntési naplókat is tartalmazza. A futtató nem nyitja meg a fagyasztott minta időszakát döntési vagy követési célra.

Teszt: `python -W error -m unittest discover -s tests -p test_weekly_report_cli.py` — szintetikus parquet-végponttól jelentésig sikeres; ez nem valós történelmi reprodukció.
