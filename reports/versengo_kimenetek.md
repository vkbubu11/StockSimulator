# Célár vagy 20%-os esés: melyik jön előbb?

Készíti: `python research/downside_cases.py`, majd `python research/competing_report.py`. Definíciók: [docs/metrics.md](../docs/metrics.md). Célár: nettó +10%, 6 naptári hónap.

## Mért gyakoriságok

Aalen–Johansen-becslés. A még nyitott vagy hibás árugrás miatt megszakadt esetek az utolsó megbízható napjukig számítanak (cenzorálás), a hiányzó belépésűek kimaradnak; a lezárult, esemény nélküliek az „egyik sem” oszlopba kerülnek. Az első négy arány összege mindig 100%.

| Csoport | Eset (ebből nyitott) | Célár előbb | −20% előbb | Azonos nap, nem tudni | Egyik sem | Célár bármikor | Célár 21 / 63 napon belül | Medián nap a célig |
|---|---|---|---|---|---|---|---|---|
| széles kör, jeles napok | 137 615 (4 691) | 76,4% | 22,7% | 0,0% | 0,9% | 87,8% | 62,3% / 81,1% | 10 |
| nagy és erős, jeles napok | 5 418 (157) | 86,1% | 13,3% | 0,0% | 0,7% | 93,9% | 69,3% / 88,3% | 10 |
| nagy és erős + 3 éves szűrő, jeles napok | 1 323 (8) | 87,3% | 12,6% | 0,0% | 0,2% | 99,3% | 73,0% / 93,9% | 9 |
| nagy és erős + 3 éves szűrő, 2021–2026 | 201 (8) | 88,9% | 11,1% | 0,0% | 0,0% | 99,5% | 68,1% / 87,9% | 12 |
| nagy és erős, jel nélkül | 1 255 (406) | 64,7% | 34,9% | 0,0% | 0,3% | 80,7% | 52,1% / 72,2% | 12 |

A „Célár bármikor” a nyers célárelérés: akkor is siker, ha a papír közben 20%-ot esett. A „Célár előbb” csak az esés nélküli utat számolja.

**Következtetés** (kézzel írt, a 2026-12-17-i futás alapján): a 3 éves szűrő után szinte minden eset eléri a célt, de kb. minden nyolcadik előbb 20%-ot esik. Aki 20%-nál eladna, annál ezek veszteségként zárulnának. A célig vezető idő fele esetben legfeljebb két hét.

## Összevetés a program szimulációjával

Véletlenszerűen kiválasztott jeles napi esetek, 2017–2026. A szimuláció a napi előszűrés modellje (GARCH, faktormodell, VIX-görbe, makroesemények), csak a döntés napjáig ismert árakkal, TimesFM nélkül. A gyakoriság ugyanannak a cégcsoportnak a korábbi években mért aránya. Brier-pontszám: kisebb a jobb.

| Kör | Kérdés | Tényleg | Szimuláció átlaga | Gyakoriság átlaga | Brier szimuláció | Brier gyakoriság | Különbség (95%) |
|---|---|---|---|---|---|---|---|
| széles kör (1422) | célár a −20% előtt | 77,9% | 68,5% | 80,4% | 0,180 | 0,175 | +0,005 (-0,016 – +0,020) |
| széles kör (1422) | −20% a célár előtt | 21,6% | 29,2% | 18,6% | 0,172 | 0,174 | -0,001 (-0,018 – +0,014) |
| széles kör (1422) | célár bármikor, nyers szimuláció | 87,8% | 80,0% | 90,0% | 0,116 | 0,111 | +0,005 (-0,017 – +0,021) |
| széles kör (1422) | célár bármikor, a program kalibrációjával | 87,8% | 77,8% | 90,0% | 0,120 | 0,111 | +0,009 (-0,017 – +0,028) |
| nagy és erős (1500) | célár a −20% előtt | 85,6% | 70,6% | 82,2% | 0,144 | 0,127 | +0,017 (-0,014 – +0,024) |
| nagy és erős (1500) | −20% a célár előtt | 13,7% | 25,3% | 17,2% | 0,132 | 0,123 | +0,010 (-0,016 – +0,022) |
| nagy és erős (1500) | célár bármikor, nyers szimuláció | 92,3% | 79,4% | 89,6% | 0,088 | 0,072 | +0,016 (-0,005 – +0,019) |
| nagy és erős (1500) | célár bármikor, a program kalibrációjával | 92,3% | 77,4% | 89,6% | 0,093 | 0,072 | +0,021 (-0,004 – +0,025) |

Pozitív különbség: a gyakoriság pontosabb. Az azonos napi, eldönthetetlen esetek fele-fele arányban számítanak. A szimuláció a döntés napi záróárból indul, a mérés a másnapi nyitóból. A program súlyait a teljes múlton kalibráltuk, ami a szimulációnak kedvez.

**Következtetés** (kézzel írt): jeles napokon a szimuláció mindkét körben óvatosabb a valóságnál, a nagy és erős cégeknél a legjobban. A mért gyakoriság Brier-pontszáma általában kisebb, de a különbség epizódonként számolva nem bizonyított. A szimuláció lecserélését ez nem indokolja; a #9-ben a kettő együtt vizsgálandó.
