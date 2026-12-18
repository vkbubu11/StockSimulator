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
