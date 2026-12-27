# Az új belépési szabályok ellenőrzésének terve (#80)

Ezt a tervet és a mérőkódot **a NYSE-eredmény megnézése előtt** rögzítjük. A git-előzmény igazolja a sorrendet. A mérést egyszer futtatjuk. Ha programhiba miatt ismételni kell, az ok a jelentésbe kerül. A kedvezőtlen eredményt is közöljük.

## Mennyire független a minta?

A két belépési szabályt (#78) és a heti adaptív küszöböt (#79) csak NASDAQ-cégeken mértük. A NYSE-törzsrészvényeken egyiket sem. **A minta mégsem érintetlen:** a piaci időszak ugyanaz, és a #12 a fagyasztott szabállyal ezeket a cégeket már egyszer mérte. Ezért az eredmény **előzetes**, és a mérés semmilyen számnál nem állít igazolt javulást. Érintetlen adat csak a 2026-12-18 utáni időszakból jöhet, ahhoz ez a mérés nem nyúl.

## Rögzített beállítások

| | |
|---|---|
| Kód | az a commit, amelyik ezt a tervet tartalmazza |
| Cégkör | ma jegyzett NYSE-törzsrészvények (`research/holdout_data.py`, A minta), legalább 2 milliárd dolláros cégérték, a fundamentális rang felső 30%-a a NYSE-cégek között, legalább 5M USD napi forgalom, nem SPAC |
| Visszahúzódás | visszaesés ≥ 5% 2016–2024-ben, ≥ 10% 2025-től |
| Kitörés | 126 napos csúcs 2016–2018-ban, 63 napos 2019-től, forgalom ≥ 1,5× |
| Heti adaptív küszöb | Visszahúzódás(5%) `1.2470503398306698`, Kitörés(126; 1,5×) `1.9736841885337775`; a minimumküszöbös futás másodlagos |
| Döntési időszak | 2016 első napjától az utolsó napig, amelynek a hat hónapja 2026-12-18 előtt lezárult |
| Vétel, kilépés | következő nyitó; bruttó +10% vagy 6 naptári hónap, stop nélkül |
| Díj | 0,45%, legalább 7 USD oldalanként, 2000 USD ügyletenként |

A paraméterek a NASDAQ-mérésből jönnek. A NYSE-adaton nincs választás.

## Kontrollok

- **#78:** ugyanannyi vétel ugyanazokon a napokon a fundamentális rang szerint, illetve egy hasonló volatilitású jogosult cég véletlen választása.
- **#79:** ugyanaz a szabály fix küszöbbel, heti plafon nélkül.

## Átfedő kimenetek

Már tartott cég nem kap új jelzést, ezért egy cég két ügylete nem fed át. A különböző cégek átfedését a 26 hetes blokkokkal végzett párosított bootstrap kezeli (`validation.weekly.compare`).

## Mikor teljesülnek a számszerű feltételek?

A #77 szerint, mind egyszerre: a találati különbség 95%-os tartománya nulla fölött van; a heti átlag 2,00–3,00; a 2–3 jelzéses hetek aránya és a nettó átlag nem rosszabb a kontrollénál; nincs függő vagy ismeretlen kimenet és hiányos nap. A #78 szabályainak mindkét kontrollt meg kell verniük. A négy elsődleges kérdést külön nézzük, a többszörös vizsgálatot nem korrigáljuk, tehát egy magányos „igen” gyenge bizonyíték.

**Bármi az eredmény, a program szabálya nem változik automatikusan.** Ha egy szabály teljesíti a feltételeket, a következő lépés a jövőbeli jelzéseinek naplózása.

A jelentés közli még: üres hetek, leghosszabb szünet, nettó átlag, 40%-nál nagyobb veszteségek, és az eredmény akkor, ha valaki egyszerre csak egy céget tart.

## Ismétlés oka

Az első futás (2026-12-27, de28001) hibával megállt, **mielőtt bármilyen eredményt kiírt volna**: a HUBB 2021-05-05-i nyitója 0,12%-kal a napi minimum alatt van (1 sor a 2,6 millióból), és a közös kiértékelő ezt elutasítja. Az ilyen nap most hiányzónak számít, ugyanúgy, mint a `paper.runner.settle()` függvényben. Más nem változott. A NASDAQ-mintában nincs ilyen sor.

## Sorrend

1. Próbafutás a NASDAQ-mintán: a kódnak a #78 és a #79 közölt számait kell visszaadnia. **Megtörtént, minden szám egyezik.**
2. A terv, a kód és a tesztek commitja.
3. A NYSE-esetek előállítása (`--build`). Csak darabszámot ír ki.
4. Egyetlen futás, majd a `reports/belepesek_ellenorzese.md`.
