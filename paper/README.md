# Napi próbakereskedés

A projekt gyökerében a New York-i zárás után, a következő nyitás előtt futtasd a teljes előszűrést, majd a naplózást.

```sh
python scan.py
python -m paper.runner
```

A parancs az utolsó lezárt kereskedési napot dolgozza fel. Nem telepít ütemezőt, nem küld megbízást. A kimaradt napokat utólag nem tölti vissza. Hálózati kivételnél a tranzakció nem rögzül, a futás megismételhető. A végleges döntés után az ismételt futás üres listát ad. A következő kereskedési nap New York-i 09:30-as nyitásától már nincs visszamenőleges vétel (late). A program a letöltés után is ellenőrzi az időt.

A stratégia a #12 befagyasztott szabálya. A fundamentális sorrendben első megfelelő cég egyetlen pozíciót foglal el, másnapi nyitós vétellel, nettó +10% célárral, hat naptári hónapos határidővel. A 126 napos előszűrésből csak a napi jellemzőket használjuk. A 90%-os találati arány nem igazolt. A modell nem ad kalibrált valószínűséget.

## A #14 számára

A helyi, Gitből kizárt `data/paper.sqlite3` adatbázist a `paper.runner.records()` olvassa be. A sorrend a beszúrás sorrendje. A `day` a döntési nap ISO dátuma, egyben az összekapcsolás kulcsa.

A `recorded_at` UTC időpont, a `holdout` a döntés napját hasonlítja a HOLDOUT_START határhoz. Történeti teszthez a run függvény now paramétere időzónás időpontot fogad.

- A `kind=attempt` az első pótolható adathibát vagy elavult előszűrést rögzíti. A következő nyitásig újra lehet próbálkozni. Ezt a sort hagyd ki a döntések számából. Ha a naphoz csak ilyen sor tartozik, nincs végleges döntés.
- `kind=decision` mellett az `action` értéke `buy` vagy `skip`. A `reason` tartalmazza az indokot. A `model_id` a befagyasztott konfiguráció SHA-256 azonosítója. A `data_id` a dátum, VIX, előszűrés időadatai és a felhasznált bemenet lenyomata alapján készül. A fundamentális `rank` nem valószínűség.
- A `buy` eredmény nélkül függőben van. A közbenső hiányzó nap nem számít érintésnek. A későbbi érvényes napokat tovább vizsgáljuk. Hiányzó belépésnél vagy eldönthetetlen kimenetnél legfeljebb a határidőig foglalt a pozíció. Nincs helyettesítő vétel. A következő futás ismét ellenőrzi az árakat.
- `kind=result` esetén a `recorded_day` az elszámolás napja, az `exit_day` a tényleges szimulált kilépés. A `status` értéke `target`, `expired` vagy `unknown`. Az utóbbinál nincs ismert kilépés vagy hozam. Ez lezárt, külön számolandó eset, a hely felszabadul. A `net` és `held_drop` tört alakú hozam és közbenső esés. A `data_id` az alkalmazott korrigált árfolyamok lenyomata. A kiértékelés a közös végrehajtási szabályt használja.
