# Második szakasz előre rögzített vizsgálata

A korábban látott NYSE és NASDAQ adatok fejlesztési minták. Javasolt új
ablak a végleges modell commitját követő első NYSE-naptól
három naptári év, legkorábban 2027-ben. A validation.prospective.freeze
bemenete a teljes commit SHA és az időzónás commitidő (git show -s --format="%H %cI").
A visszaadott naptárt, kizáró záródátumot és lenyomatot a kezdés előtt
archiváld. Az evaluate a korábban archivált fingerprint értéket várja.
A git adatok hitelességét és a rendkívüli tőzsdezárásokat külön ellenőrizd. A kezdés előtt archiváld
a modell, költségek, adatverzió és kiválasztási szabály lenyomatát. A #13
naplót külön modellverzióval, naponta futtasd, a kihagyott napokat is számold.
Ha a modell addig nem kész, a minta kiszivárog vagy a követés hiányos,
új jövőbeli ablakot kell rögzíteni. A régi napló nem igazolja az új modellt.

A validation.prospective.check_cutoff bemenete az utolsó felhasznált adat
napja, a tanító címkék lezárását és a kalibrációt is beleértve.
Az evaluate csak a záródátum után hat hónappal használható. A sessions teljes naptárát,
a napló hiánytalanságát és az utolsó felhasználási dátumot függetlenül
ellenőrizni kell. Naponta legfeljebb egy tényleges vétel szerepelhet.
A status értéke target, ha a nettó 10% hat naptári hónapon belül teljesült,
egyébként expired vagy adathiánynál unknown.

A #44 előtt nincs sikerállítás. Legalább 200 lezárt ügylet több környezetben,
95%-os alsó találati határ legalább 90%, cél előtti legalább 20%-os esés
legfeljebb 5%, portfólió-visszaesés legfeljebb 20% az előírt cél.
A worst minden ismeretlent kudarcnak vesz, a best sikernek. A rate hibaarány,
a találati intervallum [1 − ci felső, 1 − ci alsó]. Nulla hiba esetén is
közöld az upper_episode pontos felső hibahatárt. A kevés független epizód
és az elégtelen ügylettartomány bizonytalan eredmény. Egyetlen nyitott
pozíció mellett a 200 ügylet három év alatt esetleg nem gyűlik össze.

## A #44 rögzített mintája

A #59 beolvasztó commitját és a naptár lenyomatát a
`validation/plan44.py`, a 755 döntési napot a `validation/sessions44.txt`
tartalmazza. Az első nap 2027-01-04, az utolsó 2030-01-03.
A tervet a `python -c "from validation.plan44 import calendar; calendar()"`
paranccsal lehet ellenőrizni. A kereskedési naptár módosulása esetén
az eltérést ki kell vizsgálni. A korábbi tervet őrizzük meg.

A `validation.plan44.assess(events, as_of)` a `paper.runner.records()`
eseményeit várja, az értékelés legkorábbi napja 2030-07-04.
A teljes ablak minden napjára végleges döntés kell, a pótolható adathiba
önmagában nem döntés. A napló és a futtatott kód eredetét ettől függetlenül
ellenőrizni kell. A függvény a naplózott stratégiaazonosítót ellenőrzi,
a ténylegesen futtatott forráskódot ebből nem tudja igazolni.

A 200-as minimum az egymást követő, elszámolt próbavételekre vonatkozik.
Az ismeretlen eredmény az elsődleges becslésben kudarc. A párhuzamos
jelölteket csak külön, feltáró elemzésben számoljuk. A minimum alatt
az eredmény bizonytalan. A `minimum_trades_met` önmagában nem igazolja
a 90%-os célt. A kockázati határokat, piaci környezeteket és a SPY-hoz
viszonyított hozamot még külön értékelni kell.

### Napi naplóellenőrzés

A napi futás után az utolsó lezárt New York-i kereskedési nap dátumával
ellenőrizzük a helyi naplót. Példa az első hét végére

```python
from paper.runner import records
from validation.plan44 import coverage

print(coverage(records(), "2027-01-08"))
```

Az `expected` az addig esedékes napok száma, a `finalized` a végleges
döntéseké. A `missing` napokon nincs naplóbejegyzés a döntésről, az
`attempt_only` napokon csak próbálkozás volt. A `late` késedelmes kihagyás,
ami végleges döntésnek számít. A dátum a döntési napokat szűri a jelenlegi
naplóban. Korábbi naplóállapotot nem rekonstruál. A vizsgálat nem olvas
hozamokat és nem helyettesíti a záróértékelést.

### Veszteségek a záróértékelésben

Az `assess` eredményében a `losses` az ismert nettó hozamok számát
(`known`), a negatívak számát (`negative`) és a legkisebb ismert nettó
hozamot (`worst_net`) adja meg. A veszteséges ügyletek arányának két
szélső értéke (`negative_rate_min`, `negative_rate_max`) az összes vételre
vetítve az ismeretleneket előbb mind veszteségmentesnek, majd mind
veszteségesnek veszi. Ez nem konfidenciaintervallum. Vétel nélkül mindkét
arány, ismert hozam nélkül a legkisebb hozam is `None`.

A `logged_drop20` azoknak az ismert eseteknek a száma, ahol a naplózott
`held_drop` legalább 20%-os esést mutatott, akár nyereséges kilépés mellett.
A hiányzó árfolyamok és a célár napján belüli bizonytalan sorrend miatt
ebből önmagában nem dönthető el az 5%-os kockázati feltétel teljesülése.

### Összehasonlítás az SPY hozamával

A záróértékeléshez az `assess(events, as_of, spy=prices)` hívásban add át
az osztalékokra és felosztásokra korrigált SPY-adatokat. A táblázat indexe
időzóna nélküli, egyedi napi dátum, oszlopai `Open` és `Close`.
A korábbi vizsgálattal egyezően a belépés napi nyitástól a kilépés napi
zárásig számítjuk az SPY díjmentes hozamát. A részvény napközben is
elérheti a célárat, így a két kilépés időpontja eltérhet.

A `benchmark` az ismert ügyletek azonos körén (`paired`) adja meg a nettó
részvényhozam, az SPY-hozam és a különbség számtani átlagát (`mean_net`,
`mean_spy`, `mean_excess`). A 0,02 különbség 2 százalékpontot jelent.
Az ismeretlen kimenetek külön szerepelnek (`unknown`). Pár nélkül az
átlagok értéke `None`. Hiányzó szükséges SPY-árnál a számítás leáll.
Az SPY-tábla elhagyásakor nem készül összehasonlítás.
