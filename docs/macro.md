# Makroadatok a döntés zárásakor (#39)

`python -m data_pipeline.macro data data/training-v1` a projekthez tartozó
macro.parquet aznapi ^IRX és ^TNX záróértékeit használja (Yahoo Finance,
13 hetes kincstárjegy hozamindex és tízéves állampapírhozam).
A rövid hozam a kamat közelítése, a meredekség ^TNX mínusz ^IRX.
Hiányzó zárást a modul nem tölt vissza. A forrás történelmi zárásainak
esetleges utólagos korrekcióit a meglévő fájlból nem lehet ellenőrizni.

Opcionális harmadik argumentum a helyi inflációs CSV. Forrásként az
[ALFRED CPIAUCSL](https://alfred.stlouisfed.org/series?seid=CPIAUCSL)
egyes kiadásait használd. Az oszlopok period (tárgyhó első napja),
known (első kereskedési nap, amelynek zárásáig elérhető volt a kiadás),
inflation (éves százalékos változás ugyanazon kiadás két CPI értékéből).
Minden revízió külön sor. Ismeretlen publikációs idő esetén legkorábban
a következő kereskedési napot használd. A legfrissebb ismert tárgyhó
utolsó addig közölt értéke érvényes, a tárgyhó kezdetétől legfeljebb
100 napig. Mai visszamenőleges idősor nem használható kiadások helyett.

A #33 mintán a döntési napok lefedettsége mindkét hozammutatóra 100%,
inflációra 0% (nem volt kiadásonkénti export). Azonos 963 387 ismert
teszteseten, 2016-tól az évente újraillesztett logisztikus regresszió
Brier-pontszáma 0,16888040 volt, hozamokkal 0,16890883.
A kisebb érték jobb. A két mutató együtt ezen a mintán nem javított.
Az infláció hatása még nem mérhető. A modell a tanítórészben teljesen
hiányzó makromutatót kihagyja, részleges hiánynál tanítási mediánt használ.
Az összefüggő jelöltek eredménye fejlesztési összevetésre szolgál.
