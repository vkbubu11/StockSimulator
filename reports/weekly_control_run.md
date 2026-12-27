# Heti jelzések: fix és adaptív küszöb (#79)

Döntési időszak: 2016-01-04 – 2026-06-11, követés: 2026-12-14.
Explicit session coverage CSV; completeness depends on its source.

**Forrás:** [Claude 2026-12-27-i, valódi adatos reprodukciója (4f206ed)](https://github.com/vkbubu11/StockSimulator/pull/98#issuecomment-8115345571). A CSV naptár forrása a #97 által előállított 3509 tőzsdenapos, mind lefedett naptár. A bejelentett számokat a futtató mind a nyolc sorban reprodukálta; a nyers fájlok a Claude helyi környezetében vannak, Codex szintetikus parquet-végponttól jelentésig tesztelt. A történelmi részvény-univerzum teljessége nem igazolt (#31).

A két szabály és a pontos 2013–2015-ös referencia-küszöbök (Pullback: `1.2470503398306698`, Breakout: `1.9736841885337775`) rögzítettek. A táblázat csak a megjelenítéskor kerekít. Nincs hangolás a jelentés időszakán. A fix ágnak nincs heti plafonja, az adaptív ágnak három; a gyenge jelzés kedvéért nem csökkentjük a minimumot.

Ez fejlesztési vizsgálat, nem független igazolás és nem vételi ajánlás. A mai részvénylistából eredő túlélési torzítás (#31) mindkét ágat érinti. A #44 fagyasztott szabálya és mintája változatlan.

| Szabály | Küszöb | Ág | Jelzés | Heti átlag | 2–3/hét | Üres hét | Max. szünet | Célár | Nettó átlag | Súlyos veszteség | Függő / ismeretlen / nem teljesült |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Pullback(0.05) | 2013–2015 reference (1.24705) | fixed | 2358 | 4.33 | 23.1% | 128 | 20 | 70.9% | 2.4% | 33 | 0 / 0 / 0 |
| Pullback(0.05) | 2013–2015 reference (1.24705) | adaptive | 1064 | 1.95 | 71.0% | 91 | 18 | 68.9% | 1.9% | 19 | 0 / 0 / 0 |
| Pullback(0.05) | minimum (0) | fixed | 5191 | 9.52 | 17.1% | 26 | 2 | 71.8% | 1.9% | 112 | 0 / 0 / 0 |
| Pullback(0.05) | minimum (0) | adaptive | 1450 | 2.66 | 99.3% | 2 | 1 | 69.5% | 1.9% | 21 | 0 / 0 / 0 |
| Breakout(126; 1.5) | 2013–2015 reference (1.97368) | fixed | 2159 | 3.96 | 27.3% | 89 | 4 | 68.4% | 1.7% | 36 | 0 / 0 / 0 |
| Breakout(126; 1.5) | 2013–2015 reference (1.97368) | adaptive | 1081 | 1.98 | 70.5% | 77 | 6 | 68.1% | 1.1% | 24 | 0 / 0 / 0 |
| Breakout(126; 1.5) | minimum (1.5) | fixed | 3330 | 6.11 | 20.2% | 54 | 4 | 68.8% | 1.6% | 63 | 0 / 0 / 0 |
| Breakout(126; 1.5) | minimum (1.5) | adaptive | 1288 | 2.36 | 84.2% | 38 | 4 | 68.9% | 1.5% | 28 | 0 / 0 / 0 |

**A maximális számla-visszaesés nem összehasonlítható:** ugyanannyi hely mellett a két ág eltérő számú ügyletet nyit, ezért a tőkelekötés eltér. A diagnosztikai értékek a JSON-ban vannak.

## Összehasonlítás (#77)

| Szabály / küszöb | Találati arány különbségének 95%-os tartománya (százalékpont) | Javulás igazolt? |
|---|---|---|
| Pullback(0.05) / 1.24705 | -4.82 – +0.69 | nem |
| Pullback(0.05) / 0 | -5.13 – +0.95 | nem |
| Breakout(126; 1.5) / 1.97368 | -2.97 – +2.69 | nem |
| Breakout(126; 1.5) / 1.5 | -2.77 – +3.40 | nem |

A napi naplók, kimaradó hetek okai, harmadik jelzés küszöbszintjei, hiányzó napok és a teljes mérőszámok a kísérő JSON-ban. A fedezettségi proxy nem bizonyítja a teljes körű adatlefedettséget. A találati arány csak a lezárt, ismert ügyletekre vonatkozik.

## Újrafuttatás

`python research/long_entries.py --build` után `python -m research.run_weekly_control`. Az alapértelmezett naptár a `data/entry_sessions.parquet`; a `--coverage` CSV-t is elfogad, a `--coverage-proxy` csak diagnosztikai próba. A nagy JSON-jelentést helyben kell előállítani, nem része a tárolónak.
