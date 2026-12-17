# Napi próbakereskedés

A projekt gyökerében a New York-i zárás után, a következő nyitás előtt futtasd a teljes előszűrést, majd a naplózást.

```sh
python scan.py
python -m paper.runner
```

A parancs az utolsó lezárt kereskedési napot dolgozza fel. Nem telepít ütemezőt, nem küld megbízást. A kimaradt napokat utólag nem tölti vissza. Hálózati kivételnél a tranzakció nem rögzül, a futás megismételhető. Az aznap már rögzített kihagyás is végleges. Az ismételt futás üres listát ad.

A stratégia a #12 befagyasztott szabálya. A fundamentális sorrendben első megfelelő cég egyetlen pozíciót foglal el, másnapi nyitós vétellel, nettó +10% célárral, hat naptári hónapos határidővel. A 126 napos előszűrésből csak a napi jellemzőket használjuk. A 90%-os találati arány nem igazolt. A modell nem ad kalibrált valószínűséget.

## A #14 számára

A helyi, Gitből kizárt `data/paper.sqlite3` adatbázist a `paper.runner.records()` olvassa be. A sorrend a beszúrás sorrendje. A `day` a döntési nap ISO dátuma, egyben az összekapcsolás kulcsa.

- `kind=decision` mellett az `action` értéke `buy` vagy `skip`. A `reason` tartalmazza az indokot. A `model_id` a befagyasztott konfiguráció SHA-256 azonosítója. A `data_id` a dátum, VIX, előszűrés időadatai és a felhasznált bemenet lenyomata alapján készül. A fundamentális `rank` nem valószínűség.
- A `buy` eredmény nélkül függőben van. Hiányos árfolyam esetén a `price_gap` kihagyás mellett a pozíció foglalt marad. Nincs helyettesítő vétel. A következő futás ismét ellenőrzi az árakat.
- `kind=result` esetén a `recorded_day` az elszámolás napja, az `exit_day` a tényleges szimulált kilépés. A `status` értéke `target` vagy `expired`. A `net` és `held_drop` tört alakú hozam és közbenső esés. A `data_id` az alkalmazott korrigált árfolyamok lenyomata. A kiértékelés a közös végrehajtási szabályt használja.
