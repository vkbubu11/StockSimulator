# StockSimulator iPhone · iOS 17+

Xcode 16-ban nyisd meg a StockSimulator.xcodeproj projektet, válaszd a StockSimulator sémát és egy iPhone szimulátort, majd Run. Saját iPhone-hoz válaszd ki a fejlesztői csapatot, adj egyedi bundle ID-t és engedélyezd a fejlesztői módot. A telefonon nincs szükség Pythonra.

A csomag a StockSimulator.html nyolc mentett futását tartalmazza. Hálózat nélkül is használható. A keresés a mentett belépésekre vonatkozik. A célárak matematikai számítások. Az új visszateszt azonos névértékkel újraszámolja a kiválasztott időszakban lezajlott ügyleteket, beleértve a változtatható díjat. A teljes stratégia újrafuttatása és a napi döntés adatkapcsolata még hiányzik (#82). A Szimuláció az eredeti tőkeindexet mutatja, 1× sebességen másodpercenként egy tőzsdenappal.

## Ellenőrzés az ios könyvtárból

```sh
python3 export.py
swiftc Model.swift Tests/main.swift -o /tmp/stock-tests && /tmp/stock-tests
xcodebuild -project StockSimulator.xcodeproj -scheme StockSimulator -destination 'generic/platform=iOS Simulator' build
xcrun simctl terminate booted org.stocksimulator.phone
xcrun simctl openurl booted 'stocksimulator://simulation?strategy=base'
xcrun simctl openurl booted 'stocksimulator://search?symbol=MDGL'
xcrun simctl openurl booted 'stocksimulator://unknown'
```

Telepítés után az első hivatkozás hidegindításkor a Shield 60 lejátszót nyissa. Próbáld ki rövid dátumtartománnyal a négy sebességet, a szünetet és a végén az újraindítást. A második futás közben az MDGL keresésre, a harmadik az Eredménytárra váltson. Ismételd meg iPhone-on a Parancsok alkalmazás URL megnyitása műveletével, repülő módban is. A Napi döntés forrás nélkül ne mutasson jelzést.

A Swift modellteszt Linuxon lefutott. Az Xcode-fordítás, a szimulátoros és fizikai készülékes ellenőrzés még hiányzik.

## WidgetKit · StockSummary

A bővítmény az alkalmazással települ. Saját aláíráskor a StockSummary azonosítója az alkalmazás bundle ID-jával kezdődjön, a végén például .summary álljon. A főképernyőn adj hozzá egy kis és egy közepes példányt. Hosszan nyomva, a Widget szerkesztése menüben válassz az elsőn Szimulációt és Shield 60-at, a másodikon Részvénykeresőt és MDGL-t. A beállításokat a rendszer példányonként tárolja.

Ellenőrizd a két célképernyőt leállított és futó alkalmazással, majd újraindítás és átkonfigurálás után, hálózat nélkül is. A közepes méret két, a nagy hat további célt nyit. A lejátszás csak az alkalmazásban indulhat. A bővítmény kizárólag a csomag négy archív összesítését olvassa. A dátum az utolsó mentett tőzsdenap. Az élő frissítési idő és lejárat a #82 adatkapcsolatra vár. Nincs megbízási művelet vagy megosztott fiókadat. A főképernyős tesztek még nem futottak le.
