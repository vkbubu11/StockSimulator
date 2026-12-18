# Makroadatok a döntés zárásakor (#39)

`python -m data_pipeline.macro data data/training-v1` a projekthez tartozó
macro.parquet aznapi ^IRX és ^TNX záróértékeit használja (Yahoo Finance,
13 hetes kincstárjegy hozamindex és tízéves állampapírhozam).
A rövid hozam a kamat közelítése, a meredekség ^TNX mínusz ^IRX.
Hiányzó zárást a modul nem tölt vissza. A forrás történelmi zárásainak
esetleges utólagos korrekcióit a meglévő fájlból nem lehet ellenőrizni.

Az inflációhoz a [Philadelphia Fed archívumának](https://www.philadelphiafed.org/surveys-and-data/real-time-data-research/cpi)
cpiQvMd.xlsx fájlját mentsd helyben a data mappába.

```sh
python -m data_pipeline.cpi data/cpiQvMd.xlsx data/releases.csv
python -m data_pipeline.macro data data/training-v1 data/releases.csv
```

A mért forrás SHA-256 lenyomata
`d83439e6f95fd1e9751fad49da233d6e7d5d0aefd9fc87be4511c19c0ebe24f6`.
Az archívum idővel bővül. Az 1994 harmadik negyedévétől elérhető
pillanatképek február, május, augusztus és november 15-én ismert adatokat
tartalmaznak. Az első felhasználási nap konzervatívan az ezt követő
kereskedési nap. A legutolsó hónap és az egy évvel korábbi hónap
szezonálisan igazított CPI-értékeit ugyanabból az oszlopból olvassuk.
Hiányzó bázis esetén a kiadás kimarad, így 129 használható kiadás maradt.
A negyedéves mintavétel nem követi az összes havi közzétételt.

Más kiadástörténet is megadható harmadik argumentumként. Az oszlopok period (tárgyhó első napja),
known (első kereskedési nap, amelynek zárásáig elérhető volt a kiadás),
inflation (éves százalékos változás ugyanazon kiadás két CPI értékéből).
Minden revízió külön sor. Ismeretlen publikációs idő esetén legkorábban
a következő kereskedési napot használd. A legfrissebb ismert tárgyhó
utolsó addig közölt értéke érvényes, a tárgyhó kezdetétől legfeljebb
100 napig. Mai visszamenőleges idősor nem használható kiadások helyett.

A #33 mintán a döntési napok lefedettsége mindkét hozammutatóra 100%,
inflációra 42,63%. Azonos 963 387 ismert
teszteseten, 2016-tól az évente újraillesztett logisztikus regresszió
Brier-pontszáma 0,16888040 volt, hozamokkal 0,16890883.
A kisebb érték jobb. A két mutató együtt ezen a mintán nem javított.
A két hozammutatóval és inflációval együtt 0,16700330-ra javult a pontszám.
Ez önmagában nem igazol statisztikailag szignifikáns javulást. A modell a tanítórészben teljesen
hiányzó makromutatót kihagyja, részleges hiánynál tanítási mediánt használ.
Az összefüggő jelöltek eredménye fejlesztési összevetésre szolgál.
