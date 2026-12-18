# Céges események és hírek hatása

Készíti: `python research/event_data.py`, majd `python research/event_report.py`. Esetek: a #33 mintájának jeles napi, volatilis, likvid jelöltjei.

**Időbélyeg:** a SEC befogadási ideje; 16:00 (New York) után vagy tőzsdeszünnapon beadott bejelentés csak a következő tőzsdenap zárásától számít. A módosítás (…/A) nem írja át az eredeti eseményt, ugyanaz a beadás egyszer számít. A hír napja ismert, az órája nem, ezért a következő tőzsdenaptól számít.

## Lefedettség

- **A ticker → CIK megfeleltetés a SEC mai listájából jön.** Ha egy tickert korábban más cég használt, a régi döntésekhez az új cég beadásai kerülhetnek; ezt ingyenes forrásból nem tudjuk teljesen kizárni (#31).
- SEC-beadás a jelölt cégre: 100,0% (2016 óta), 99,9% (mindig). A 8-K tételszámai 2004 augusztusa óta léteznek.
- Hír az előző 5 napban: a jelöltek 55 esetében. Az ingyenes hírminta (FNSPID, 2018–2023) 37 céget fed le, ezek közül 10 volt valaha jelölt; a hírek hatása ezért ezen a cégkörön nem mérhető.

## Egy-egy esemény mellett (2016 óta, ismert kimenetű jelöltek)

| Esemény | Jelölt | Elérte a célt | −20% előbb |
|---|---|---|---|
| gyorsjelentés az előző 5 napban | 9 262 | 90,9% | 24,7% |
|   nélküle | 125 716 | 89,7% | 25,4% |
| 8-K az előző 21 napban | 84 414 | 90,3% | 24,9% |
|   nélküle | 50 564 | 89,1% | 26,2% |
| részvénykibocsátási dokumentum (424B, S-1, S-3), 63 nap | 36 884 | 88,4% | 29,3% |
|   nélküle | 98 094 | 90,4% | 23,9% |
| vezetőváltás (5.02), 63 nap | 54 681 | 90,4% | 25,1% |
|   nélküle | 80 297 | 89,4% | 25,6% |
| kivezetési figyelmeztetés (3.01), 126 nap | 8 167 | 89,0% | 29,5% |
|   nélküle | 126 811 | 89,9% | 25,1% |
| visszavont beszámoló (4.02), 252 nap | 3 287 | 84,6% | 34,8% |
|   nélküle | 131 691 | 89,9% | 25,2% |
| gyorsjelentés várható kb. egy hónapon belül | 23 850 | 90,0% | 24,5% |
|   nélküle | 111 128 | 89,8% | 25,6% |

Ezek egymással összefüggő esetek; a különbség önmagában nem okhatás.

## Javít-e a modellen?

Ugyanaz a #34 modell (bemenetek: rv, log_dv, dd, rank, no_rank, vix, ret3y, log_mc, no_mc), egyszer az eseményekkel kiegészítve. Tesztévek 2016–2026, évente csak a korábban lezárult esetekből tanulva. Negatív különbség: az események javítanak.

| Kérdés | Modell | Teszteset | Brier, alap | Brier, eseményekkel | Különbség (95%, epizódonként) |
|---|---|---|---|---|---|
| célár 6 hónapon belül | logisztikus | 134 978 | 0,0962 | 0,0966 | +0,0003 (+0,0000 – +0,0006) |
| célár 6 hónapon belül | döntési fák | 134 978 | 0,0976 | 0,0981 | +0,0004 (-0,0002 – +0,0010) |
| −20% a célár előtt | logisztikus | 134 838 | 0,1976 | 0,1973 | -0,0004 (-0,0014 – +0,0014) |
| −20% a célár előtt | döntési fák | 134 838 | 0,2002 | 0,1997 | -0,0005 (-0,0013 – +0,0009) |

**Következtetés** (kézzel írt, a 2026-12-18-i futás alapján)

1. **Az események nem javítják a modellt:** a Brier-különbségek a negyedik tizedesjegyben vannak, és a hibahatárok átlógnak a nullán (a célár-modellnél inkább rontanak).
2. **Két esemény mellett rosszabb a kimenet:** a visszavont beszámoló (4.02) után 84,6% a célárelérés és 34,8% a −20% előbb, a friss részvénykibocsátási dokumentum mellett 88,4% és 29,3%; a többi jelöltnél kb. 90% és 25%. Ezek ritkák és összefüggő esetek; a #42-ben előre rögzített kizárási jelöltként érdemes vizsgálni őket, bizonyítéknak nem elegendők.
3. **Hírekből ingyenes forrással ez a kérdés nem vizsgálható:** a jogszerűen használható minta nem fedi le a jelölt cégeket.
