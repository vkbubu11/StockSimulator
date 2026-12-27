# StockSimulator iPhone · iOS 17+

Xcode 16-ban nyisd meg a StockSimulator.xcodeproj projektet, válaszd a StockSimulator sémát és egy iPhone szimulátort, majd Run. Saját iPhone-hoz válaszd ki a fejlesztői csapatot, adj egyedi bundle ID-t és engedélyezd a fejlesztői módot. A telefonon nincs szükség Pythonra.

A csomag a StockSimulator.html nyolc mentett futását tartalmazza. Hálózat nélkül is használható. A keresés a mentett belépésekre vonatkozik. A célárak matematikai számítások. Az új visszateszt azonos névértékkel újraszámolja a kiválasztott időszakban lezajlott ügyleteket, beleértve a változtatható díjat. A teljes stratégia újrafuttatása még hiányzik. A Napi döntés nézetválasztójában a naplózott döntés, a jelöltlista és a próbaszámla érhető el. A három nézet az `api/README.md` szerinti kiszolgálót használja. A belépési kód csak a kulcstartóba kerül. A teljes válaszokat kizárólag memóriában tartjuk. A Szimuláció az eredeti tőkeindexet mutatja, 1× sebességen másodpercenként egy tőzsdenappal.

## Ellenőrzés az ios könyvtárból

```sh
python3 export.py
swiftc Model.swift Remote.swift Tests/main.swift -o /tmp/stock-tests && /tmp/stock-tests
xcodebuild -project StockSimulator.xcodeproj -scheme StockSimulator -destination 'generic/platform=iOS Simulator' build
xcrun simctl terminate booted org.stocksimulator.phone
xcrun simctl openurl booted 'stocksimulator://simulation?strategy=base'
xcrun simctl openurl booted 'stocksimulator://search?symbol=MDGL'
xcrun simctl openurl booted 'stocksimulator://unknown'
```

Telepítés után az első hivatkozás hidegindításkor a Shield 60 lejátszót nyissa. Próbáld ki rövid dátumtartománnyal a négy sebességet, a szünetet és a végén az újraindítást. A második futás közben az MDGL keresésre, a harmadik az Eredménytárra váltson. Ismételd meg iPhone-on a Parancsok alkalmazás URL megnyitása műveletével, repülő módban is. A Napi döntés forrás nélkül ne mutasson jelzést.

Az előző verzió (#101) Swift-tesztje és szimulátoros fordítása a [macOS-futásban](https://github.com/vkbubu11/StockSimulator/actions/runs/52095034535) sikerült. Az új verzióhoz futtasd a fenti teszteket is. A `bash Tests/simulator.sh UDID` parancs külön iPhone-szimulátoron lefuttatja a StockRoutes felületi tesztet. Az UDID az `xcrun simctl list devices available` kimenetéből választható. A teszt leállított állapotból nyitja meg a Szimulációt, majd ugyanabban a folyamatban ellenőrzi a további hat nézetet, az ismeretlen hivatkozást és a stratégiaváltást. A navigációs címet és a munkaterület-választó tesztazonosítóját olvassa. Az azonosító csak a STOCK_ROUTE_TEST feltétellel fordított szimulátorban tartalmazza a célképernyőt, a stratégiát, a részvénykódot és a folyamat számát. A teszt nem helyettesíti a fizikai készülékes és elrendezési próbát.

Kapcsolat ellenőrzése a szimulátorban: a számítógépen fusson a `python -m api.server`, a cím `http://127.0.0.1:8520`. Nézd meg a belépést, a leállított kiszolgálót (a korábbi adat a hibával együtt marad, az érvényesség lejárta után elavultként), az új kód utáni kiléptetést, és hogy kijelentkezés után semmilyen korábbi adat nem látszik. Ellenőrizd mindhárom nézetet. A jelöltek az előszűrés eredményei. Friss listán a szerver signal_day mezője alapján külön felirat jelzi a jelzésnapot, a vétel nélküli napot vagy a nem igazolható állapotot. Elavult listán ez a felirat nem jelenik meg. A próbaszámlán a tervezett vétel nyitáskor eltűnik, a nem igazolt teljesülés elkülönül a naplózott pozíciótól. A frissítés és a kijelentkezés mindhárom nézetre vonatkozik.

## WidgetKit · StockSummary

A bővítmény az alkalmazással települ. Saját aláíráskor a StockSummary azonosítója az alkalmazás bundle ID-jával kezdődjön, a végén például .summary álljon. A főképernyőn adj hozzá egy kis és egy közepes példányt. Hosszan nyomva, a Widget szerkesztése menüben válassz az elsőn Szimulációt és Shield 60-at, a másodikon Részvénykeresőt és MDGL-t. A beállításokat a rendszer példányonként tárolja.

Ellenőrizd a két célképernyőt leállított és futó alkalmazással, majd újraindítás és átkonfigurálás után, hálózat nélkül is. A közepes méret két, a nagy hat további célt nyit. A lejátszás csak az alkalmazásban indulhat. A mentett összesítéseknél a dátum az utolsó mentett tőzsdenap. A Napi döntés widget az appban frissített napló állapotát és utolsó frissítési idejét mutatja. A részleteket koppintással lehet megnyitni. A widget nem küld megbízást.

### A Napi döntés widget adatmegosztása

Mindkét célhoz engedélyezd ugyanazt az App Groupot a Signing & Capabilities alatt. Az azonosító `group.` és az alkalmazás bundle ID-ja együtt, például `group.org.stocksimulator.phone`. A widget bundle ID-ja az alkalmazásé a `.summary` végződéssel. Megosztási jogosultság nélkül a gyorshivatkozás és az archív nézetek működnek, a napló állapota nem érhető el.

A megosztott fájl egy állapotot, szükség esetén egy helyi figyelmeztetéskódot és legfeljebb három időpontot tartalmaz. Nincs benne részvénykód, vételi döntés, szervercím, belépési kód vagy fiókazonosító. Az alkalmazás a Napi döntés megnyitásakor, az előtérbe visszatérve és kézi frissítéskor kér adatot. A widget a lejárati időket előre megkapja, saját hálózati kérést nem indít. A megjelenítés időzítését a WidgetKit kezeli. Kijelentkezés után a megosztott állapot törlődik és az app frissítést kér.

Fizikai készüléken még ellenőrizendő a jogosultság, az offline lejárat, kijelentkezés, a két példány és a három méret. Ellenőrizd, hogy a részleges lista figyelmeztetése az alkalmazásban és a widgeten is olvasható. A kiszolgáló szabad szövege nem kerül a megosztott fájlba.
