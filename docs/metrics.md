# A siker és a veszteség mérési szabályai

Ez a dokumentum a [#2](https://github.com/vkbubu11/StockSimulator/issues/2) jegy eredménye. Minden visszateszt, modell és riport ezeket a definíciókat használja. A példák gépi alakja: [`tests/fixtures/metrics_examples.json`](../tests/fixtures/metrics_examples.json), a hozzá tartozó referencia-számítás: [`tests/test_metrics_examples.py`](../tests/test_metrics_examples.py). Az [#5](https://github.com/vkbubu11/StockSimulator/issues/5) megvalósításának ugyanezeket a példákat kell teljesítenie.

## 1. Időrend és árak

| Jel | Jelentés |
|---|---|
| D | Döntés napja: minden bemenet a D napi záróárig ismert adat. |
| E | Belépés: a D utáni első kereskedési nap nyitóárán, `P = nyitó × (1 + csúszás)`. |
| A | A papírra költött összeg díj nélkül (alap: 2000 USD). Törtrészvény megengedett. |
| díj(x) | `max(0,45% × x, 7 USD)`, vételkor és eladáskor is. |
| K | A ténylegesen kifizetett pénz: `A + díj(A)`. Minden nettó hozam nevezője ez. |

Nettó hozam S eladási áron, `V = A × S / P` értékkel: `(V − díj(V) − K) / K`.

2000 USD-nél a bruttó +10% nettó **+9,01%**. A nettó +10%-hoz bruttó **+10,99%** kell; 500 USD-nél már +12,94%, mert a minimumdíj arányaiban nagyobb.

## 2. Két mérés, külön riportálva

| | Fő mérés | Összehasonlító mérés |
|---|---|---|
| Célár | nettó +10% | bruttó +10% |
| Határidő | 6 naptári hónap | 126 kereskedési nap, E az 1. nap |
| Beállítás | `target_basis="net"`, `horizon_unit="calendar_months"`, `horizon=6` | `target_basis="gross"`, `horizon_unit="trading_days"`, `horizon=126` |

- A naptári határidő az **utolsó kereskedési nap E + 6 hónapig, azt is beleértve**. Ha a célhónapban nincs ilyen nap, a hónap utolsó napja számít (augusztus 29. → február 28.; ha ez szombat, akkor február 27.).
- A kereskedési napokat a tőzsde naptára adja, nem a papír saját adatsora. Így a kereskedés felfüggesztése nem nyújtja meg a határidőt.
- A két mérés számait nem szabad egy táblázatoszlopban keverni. A repó eddigi számai az összehasonlító mérést követik.

## 3. Mikor teljesül a célár?

- A célár az a limitár, amelyen az eladás a kívánt hozamot adja. **Teljesült**, ha a napi csúcs legalább `célár × (1 + 0,25%)`. A puszta érintés nem elég.
- Az E nap csúcsa már számít, mert a vétel nyitáskor történt. A határidő napja is számít.
- Felfelé réssel nyitó napon az elszámolt ár óvatosságból a célár, nem a magasabb nyitóár.
- A teljesülés utáni áresés semmilyen mutatóba nem számít bele.
- Ha a határidőig nem teljesül: eladás a határidő napjának záróárán, csúszással és díjjal (`lejárt`).

## 4. Veszteségküszöbök: −10%, −15%, −20%

Ezek **kutatási küszöbök, nem eladási megbízások**: a pozíciót nem zárják le. A P vételárhoz képest, bruttó értékben mérjük őket; érintés, ha a napi mélypont eléri a küszöböt.

Minden küszöbre külön kategória készül:

| Kategória | Feltétel |
|---|---|
| `target_first` | A célár a küszöb érintése előtt teljesült. |
| `loss_first` | A küszöb érintése előbb volt. A célár később még teljesülhet; ez a nyers célárelérést nem rontja. |
| `ambiguous` | Ugyanazon a napon mindkettő megtörtént, és a sorrend napi adatból nem derül ki. |
| `neither` | A határidőig egyik sem. |

Azonos napi kettős érintésnél csak a nyitóár dönthet: ha már a nyitó eléri a teljesülési szintet, `target_first`; ha a nyitó a küszöbön vagy alatta van, `loss_first`; különben `ambiguous`. Az `ambiguous` esetet tilos bármelyik oldalhoz csendben hozzáadni: a „siker a veszteség előtt” arányt két határral közöljük (mind veszteség – mind siker).

Réssel lefelé nyitó napon a veszteség mértéke a tényleges mélypont, nem a küszöb.

**Közbenső esés (`drop`):** óvatos, napi adatokból számolt alsó korlát, **nem a ténylegesen átélt veszteség**. A legalacsonyabb mélypont P-hez képest E-től a teljesülés napjáig, azt a napot is beleértve, különben a határidőig.

Ez az egyetlen kivétel a 3. pont szabálya alól, hogy a teljesülés utáni esés nem számít: a teljesülés napján a mélypont az eladás után is lehetett, és ezt napi adatból általában nem tudjuk szétválasztani. A 2. példában tudjuk: a pozíció nyitáskor lezárult, a −21% már utána volt. Ezért a `drop` nem kerülhet a nettó eredménybe és a küszöbök kategóriáiba, és riportban „napi alsó korlát” néven szerepel.

## 5. Cenzorálás és kivezetés

- **Érett eset:** a teljes ablak eltelt, vagyis a piac adatai elérik a határidőt. **Arány csak érett esetekből számolható.**
- **Nyitott eset:** a határidő még nem telt el. Akkor is kimarad az arányból, ha a célár már teljesült. Enélkül a friss, gyorsan nyerő vételek bekerülnének, a még bizonytalanok nem, és az arány szebb lenne a valósnál.
- **Kivezetett (`delisted`):** a papír adata a határidő előtt megszűnik, a piacé nem, és addig nem volt teljesülés. Érett esetnek számít, és nem siker. Ha ismert a kivezetési érték, azzal számolunk, különben az utolsó árral és −100%-kal is közöljük.
- Hiányzó adat miatt kihagyott eset darabszámát mindig közölni kell.

## 6. Nevezők

| Mutató | Számláló / nevező |
|---|---|
| Találati arány | teljesült / érett |
| Sikertelen arány | (lejárt + kivezetett) / érett |
| Siker x% veszteség előtt | `target_first` / érett, az `ambiguous` nélkül és vele együtt |
| Ajánlási lefedettség | jeles napok legalább egy ajánlással / összes jeles nap |
| Jelgyakoriság | jeles napok / összes kereskedési nap |
| Átlagos nettó eredmény | az érett esetek nettó hozamának átlaga, a sikertelenekkel együtt |

Minden arány mellett szerepel az esetek, a **különböző cégek**, a **döntési napok** és a **piaci epizódok** száma. Egy epizód a 30 naptári napnál nem távolabbi jeles napok sora. Az esetek erősen összefüggnek, ezért a bizonytalanság alapja az epizód, nem az eset ([#4](https://github.com/vkbubu11/StockSimulator/issues/4)).

**Jelzés nélküli nap:** nincs ajánlás, tehát nem siker és nem kudarc; a találati arányba nem kerül be. Összehasonlításként külön oszlopban mérhető. **Jeles nap üres listával** szintén nem kudarc, de a lefedettséget csökkenti.

## 7. Elemzési egységek

1. **Eset** – minden cég minden jeles napon. Modellezéshez.
2. **Döntési nap** – naponként átlagolva. A sok céget adó napok így nem nyomják el a többit.
3. **Egymás utáni ügylet** – egyszerre egy cég: ha a pénz szabad, a lista első cége, és a következő vétel csak a kiszállás utáni jeles napon történhet. **Ez felel meg a felhasználó tényleges használatának**, ezért a fő riportban mindig szerepel.

Az eddigi méréseknél ugyanarra a listára az eset- és az ügyletalapú arány nagyon eltért (2021–2026: 6% és 20%), ezért az egységet mindig ki kell írni.

## 8. Kézi példák

2000 USD, P = 100, nettó cél: célár 110,99, teljesülési szint 111,27. A 4. példa a [#1](https://github.com/vkbubu11/StockSimulator/issues/1) közös mintája, ott P = 102.

| # | Helyzet | Nyers kimenet | −10% / −15% / −20% |
|---|---|---|---|
| 1 | Mélypont 88, két nappal később csúcs 112 | teljesült | loss_first / target_first / target_first |
| 2 | Réssel fel: nyitó 115, aznapi mélypont 79 | teljesült | target_first mindhárom; a −21% alsó korlát az eladás utáni |
| 3 | Réssel le: nyitó 78, aznapi csúcs 112 | teljesült | loss_first mindhárom, közbenső esés −23% |
| 4 | Kettős érintés: csúcs 116, mélypont 80 | teljesült | ambiguous mindhárom |
| 5 | Kettős érintés a belépés napján | teljesült | ambiguous / ambiguous / target_first |
| 6 | Csúcs 111,10: érinti a célárat, de a szintet nem éri el | lejárt | neither mindhárom |
| 7 | Teljesülés pontosan a határidő napján | teljesült | target_first mindhárom |
| 8 | Teljesülés a határidő után egy nappal | lejárt | neither mindhárom |
| 9 | Az adat a határidő előtt véget ér | nyitott, arányból kimarad | – |
| 10 | Már teljesült, de a határidő még nem telt el | teljesült, arányból kimarad | – |
| 11 | A papír megszűnik, a piac megy tovább | kivezetett, nem siker | loss_first mindhárom |

A 11 példából 9 érett: a találati arány 6 / 9 = 66,7%. A 10. példa helytelen beszámításával 7 / 10 = 70% lenne.

## 9. Ismert eltérések a mostani kódban

- `entry_study.ticker_cases` és `trade` a papír saját napjait számolja, nem a tőzsde naptárát.
- A `research/one_stock_check.py` 2026. december 17-i első számai a nyitott eseteket kihagyták, a friss nyerteseket nem. Érett esetekre javítva: 2021–2026, új szűrő 0 / 190 (18 cég), a többi nagy és erős cég 7,7% (előtte 0 / 195 és 7,0%).
- Az adatokban csak ma is jegyzett cégek vannak ([#3](https://github.com/vkbubu11/StockSimulator/issues/3)), ezért minden eddigi arány kedvezőbb lehet a valósnál.
