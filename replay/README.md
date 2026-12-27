# Szimuláció és long döntéstámogatás

A program Szimuláció menüje egyszerre egyetlen nyitott pozíciót tart. A teljes pénz egy cégben van nettó +10%-ig vagy legfeljebb 6 hónapig, új vétel csak az eladás után, a következő jelnél jön. Az Új visszateszt portfóliópróbája is csak a lista első cégét veszi meg.

A különálló StockSimulator.html Szimuláció lapja a korábbi, egyszerre több pozíciót tartó stratégiákat játssza le. Válassz stratégiát és időszakot. A lejátszás történeti, a mentett napi zárások között halad. Az 1× sebesség másodpercenként egy tőzsdenap. A 2×, 5× és 10× a léptetési gyakoriságot módosítja. A csúszka, az egynapos léptetés és az Elejére gomb szünetelteti a lejátszást. Menet közben a legutóbbi 25 kötés, megállításkor a teljes időszaki lista látható.

Az időszak egy meglévő szimuláció részlete. Az áthozott pozíciók is részei a számlának. A zárónap nem kényszerít eladást. A hozam alapja a kezdés előtti záró számlaérték vagy az eredeti induló tőke. A nyitott sorokban a bruttó változás a vételi ártól az adott záróárig értendő. A számlagörbe 0,1% díjat tartalmaz oldalanként. A napló az aznapi vételeket és eladásokat is tartalmazza. A jelzési időszak után a már nyitott ügyletek még kifuthatnak. A teljes napló a böngészőben van, így ez a nézet nem használható vaktesztként.

## Reprodukció

A HTML a korábbi Adaptive naplók mellett csak a nyitott pozíciók értékeléséhez szükséges napi zárásokat tartalmazza. Az árakat az eredeti Adaptive download.py által normalizált zjplab/US-Trading-Data és wumiq/us_stock_eod adatokból számítjuk. A replay/build_prices.py egyetlen argumentuma a normalizált adatkönyvtár. A kimeneti marks.json a HTML const marks változójának adata. A kiválasztási és túlélési torzítás a forrásmintából megmaradt.

A projekt gyökeréből futtatható ellenőrzések

- `python replay/verify.py` minden tőzsdenapon újraszámolja a készpénzt, a tartott pozíciók számát és a számlaértéket.
- `python replay/check_browser.py` Playwright és Chromium telepítése után teszteli a mobil és asztali nézetet. A CHROMIUM_PATH környezeti változóval külön böngésző is megadható.
- `python -m pytest -q tests test_sim.py` az alkalmazás tesztjeit futtatja a projekt adataival.

## Kódáttekintés és munkamegosztás

A 2e310ef állapotban a GitHub keresésében elérhető 133 Python-fájl szerkezeti vizsgálata után a szűrés, a portfólió, a próbakereskedés és a validáció útvonalát részletesen ellenőriztem. A fagyasztott #44 értékelés szabályai és a #31 adatlefedettségi feladat külön maradnak.

| Terület | Codex | Claude |
| --- | --- | --- |
| Napi döntés | #69 időhelyes pillanatkép, utána #71 magyarázat | #75 hibás és hiányzó adatok elkülönítése |
| Kockázat | Független ellenőrzés | #70 előrejelzés és kalibráció, #72 költségek és korlátok |
| Lejátszás | #73 új futások exportja | #74 független ellenőrzés |
| Tesztelés | #76 kutatási és tesztfuttatás szétválasztása | Tiszta telepítés ellenőrzése |

A felosztás javaslat. A #69 és #75 lezárásáig a történelmi eredménytárból nem szabad aktuális vételi ajánlást levezetni. A #70 kockázati vizsgálathoz a lezárt ügyletek későbbi kimenete csak értékelési címke lehet.
