# Felületi ellenőrzés (#84)

```sh
pip install playwright && python -m playwright install chromium
python -m streamlit run app.py --server.headless true --server.port 8503
python ui/check_layout.py --url http://localhost:8503
```

A `--view /p5` egy nézetet futtat, a `--shots MAPPA` képeket ment, az `--url` nélküli futás csak a `StockSimulator.html` lapjait nézi. Hibánál a kilépési kód 1.

Minden nézet 320, 375, 390, 430, 768, 1024 és 1440 pixel szélességgel, a négy telefonméret fekve is fut, 100%-os és kétszeres betűmérettel. Az ellenőrzés jelzi az egymásra írt szöveget, a levágott feliratot, a takart vagy képernyőn kívüli vezérlőt, a teljes oldalas vízszintes görgetést és az elérhetetlen menüt. A `/p2`, `/p3`, `/p4`, `/p5` és a részletes nézet élő Yahoo-adatot és a helyi `data` mappát használja.

A program egyetlen, világos megjelenést használ. Sötét rendszerbeállításnál is ez látszik, a HTML-lapok és a Célárszámítás így is lefutott.

## Hibalista

| Nézet | Szélesség | Hiba | Javítás |
| --- | --- | --- | --- |
| Összes | összes | Két külön menü és színvilág egymás mellett | Egy felső menü, közös téma |
| Új visszateszt | 320–430 | A naptár napjai egy oszlopba estek | Ötoszlopos rács minden méretben |
| Új visszateszt | 320–667 | Az „elérte” felirat a megbízás feliratára íródott | A vonalak felirata bal oldalon |
| Célárszámítás | 430 | A jelmagyarázat ráírt a dátumokra | Jelmagyarázat a grafikon fölött |
| Célárszámítás, Új visszateszt | több | Levágott mutatócímkék és értékek | Sortörés |
| Eredménytár, Szimuláció | 320, 932, 1024 (200%) | Oldalas görgetés, levágott fülek, egymásra írt számok | Törhető sorok, betűmérethez igazodó kártyák |
| Portfóliópróba lejátszó | összes | 40–42 pixel magas gombok | Legalább 44 pixel, telefonon 16 pixeles betű |
| Eredménytár, Szimuláció | telefon | 14 pixeles mezőnél az iPhone ránagyít | 16 pixel érintőképernyőn |

![Előtte](../docs/ui/elotte.png)
![Utána](../docs/ui/utana.png)

## Ami nincs ellenőrizve

- Valódi iPhone, a Safari képernyő-billentyűzete és a biztonságos kijelzőterület. A 320 pixel magas fekvő méret csak közelíti a billentyűzettel lecsökkent helyet.
- A Streamlit saját „4 more” menüfelirata 768 pixelnél angol marad.
- A táblázatok vászonra rajzolt cellái, ezeket csak képen néztem.
- A #81 iPhone-kliens és a #83 widget. Ezek elkészültéig a jegy nyitva marad.
