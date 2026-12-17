# Ki lehet-e szűrni előre a nagyot bukó papírokat? Irodalomkutatás és saját ellenőrzés

Készült: 2026-12-15. A kérdés: a javasolt papírok kb. 12%-a nem éri el a célárat, és ezek átlagosan 40%-ot buknak. Melyek ezek, meg lehet-e mondani előre?

**Rövid válasz:** papíronként csak nagyon gyengén. A csoportok kockázata jól becsülhető, az egyes összeomlások nem. Az irodalom megoldása ezért nem egyetlen jobb jel, hanem három réteg: (1) a rossz csoportok kizárása, (2) sok, időben is szétosztott kis pozíció, (3) a beszállás időzítése. Az elsőt és a harmadikat a program már használja.

Jelölés: [T] = a teljes szövegből olvastam ki az eredményeket (a kulcsrészeket és táblázatokat, nem az egész cikket), [K] = csak kivonatot vagy másodlagos összefoglalót láttam.

## 1. Mennyire jelezhető előre egyetlen papír összeomlása?

| Tanulmány | Mit mértek | Eredmény |
|---|---|---|
| [Kaya, Reichmann, Reichmann (2025, JBFA)](https://www.econstor.eu/bitstream/10419/319309/1/JBFA_JBFA12831.pdf) [T] | Következő évi összeomlás (heti hozam 3,09 szórással az átlag alatt), 37 pénzügyi változó + a 10-K szövege, gépi tanulás | Legjobb egyedi modell AUC 56,3%, szám + szöveg együttes 57,1% (50% = véletlen). Legfontosabb változók: korábbi negatív ferdeség és cégméret |
| [Li, Wang (2026, arXiv, nem lektorált)](https://arxiv.org/abs/2608.26115) [T] | 5 napos összeomlás opciós adatokból, 12 millió cég-nap | 5 napra: AUC 0,706 nyugodt piacon, 0,561 magas volatilitásnál. 21 napra viszont fordítva: 0,586 nyugodt piacon, 0,615 magas volatilitásnál. Nem általános tehát, hogy pánikban gyengébb |
| [Extrém hozamok előrejelzése (2026, J. Banking & Finance)](https://www.sciencedirect.com/science/article/abs/pii/S0378426626001111) [K] | Egyedi összeomlás, gépi tanulás | Pontosság 0,59; fontos: volatilitás, illikviditás, korábbi hozam, alapadatok |
| [Campbell, Hilscher, Szilagyi (2011, JOIM)](https://dash.harvard.edu/entities/publication/73120378-80fc-6bd4-e053-0100007fdf3b) [T] | Csőd / kivezetés, 8 változó | Magyarázóerő (pszeudo-R²): 1 hónapra 31,6%, 1 évre 11,8%, 3 évre 4,1%. A legveszélyeztetettebb 1% évi 26%-kal maradt el az S&P 500-tól (1981–2008) |

**Tanulság:** még a legjobb, fizetős adatokra épülő modellek is csak kicsivel jobbak a véletlennél. Csődöt jobban lehet jelezni, mint árfolyam-összeomlást.

## 2. Mely papírcsoportok buknak gyakrabban?

- **Pénzügyileg gyenge cégek:** kis nyereség, sok adósság, kevés készpénz, rossz korábbi hozam, nagy ingadozás, kis méret (Campbell és társai). *A programban: fundamentális pontszám.*
- **„Lottó” papírok:** a nagy nyereség és az összeomlás esélye együtt jár, és a magas összeomlás-valószínűségű papírok átlagosan rosszul teljesítenek ([Conrad, Kapadia, Xing 2014](https://ideas.repec.org/a/eee/jfinec/v113y2014i3p455-475.html) [K]; [Jang, Kang](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=3095914) [K]).
- **Nagy zuhanás után:** a nagy veszteség hajlamos ismétlődni, főleg a kisbefektetők által tartott papíroknál ([Atilgan, Bali, Demirtas, Günaydin 2020](https://econpapers.repec.org/RePEc:eee:jfinec:v:135:y:2020:i:3:p:725-753) [K]).
- **Megugró forgalom és hosszú emelkedés után** gyakoribb a negatív ferdeség ([Chen, Hong, Stein 2001](https://www.nber.org/papers/w7687) [K]). Iparági szinten a nagy felfutás, a volatilitás és a részvénykibocsátás növeli az összeomlás esélyét ([Greenwood, Shleifer, You 2019](https://shleifer.scholars.harvard.edu/publications/bubbles-fama) [K]).
- **Könyvvizsgálói figyelmeztetés a cég fennmaradására:** utána egy évig alulteljesítés; a lottó-jellegű cégeknél 17–32% ([Kausar, Kumar, Taffler 2025](https://wrap.warwick.ac.uk/192201) [K]; [Kausar, Taffler, Tan 2009](https://econpapers.repec.org/RePEc:bla:joares:v:47:y:2009:i:1:p:213-239) [K]).
- **Késve beadott jelentés (NT 10-K / NT 10-Q):** öt nap alatt átlag −2,0% / −2,9%, majd hónapokig további lecsúszás ([Bartov, Konchitchki](https://faculty.haas.berkeley.edu/yaniv/files/Papers_Publications/SEC-Filings-Regulatory-Deadlines-Capital-Market-Consequences_Bartov-Konchitchki_AH.pdf) [K]).
- **Tőzsdei hiánypótlási felszólítás:** negatív reakció; a saját tőke hiánya súlyosabb jel, mint az 1 dollár alatti ár ([Guragai 2022](https://ideas.repec.org/a/eee/advacc/v59y2022ics0882611022000359.html) [K]).
- **Megváltozott éves jelentés szövege** később rosszabb hozamot jelez ([Cohen, Malloy, Nguyen 2020](https://www.nber.org/papers/w25084) [K]). *Ezt nem mértük.*
- **Magas kölcsönzési díj és shortkereslet** rosszabb hozamot jelez ([Cohen, Diether, Malloy](https://www.cis.upenn.edu/~mkearns/finread/cohen.pdf) [K]). *A kölcsönzési díj múltja ingyen nem elérhető.*

## 3. Stop-loss, időzítés, pozícióméret

- **Stop-loss:** ha a hozamok nem jelezhetők előre, a stop csak rontja az átlagos hozamot; lendületnél segíthet, visszapattanásnál árt ([Kaminski, Lo 2014](https://dspace.mit.edu/handle/1721.1/114876) [K]). Ez egyezik a saját mérésünkkel: 14 stopból egyik sem javított.
- **Miért működik a VIX-jel?** Pánikban kevesen mernek vásárolni, és aki mégis vesz, azért prémiumot kap; ez a prémium a VIX-szel nő ([Nagel 2012](https://www.nber.org/papers/w17653) [K]).
- **Szétosztás:** az egyedi papírok kockázata idővel nőtt, ezért több papír kell ugyanakkora védelemhez ([Campbell, Lettau, Malkiel, Xu 2001](https://www.nber.org/papers/w7590) [K]). A volatilitás szerinti kitettség-igazítás előnye mintán kívül vitatott ([Cederburg és társai](https://www.lehigh.edu/~xuy219/research/COWY.pdf) [K]).

## 4. Saját ellenőrzés az irodalom ötleteivel

Adat: 2178 NASDAQ-cég, 465 ezer SEC-beadvány, 1,2 millió napi eset; célár +10%, 126 nap, volatilitás ≥ 80%, forgalom ≥ 1M USD, gyenge fundamentum nélkül, díjakkal. „Nagy bukás” = nem érte el a célt, és 30%-nál többet esett.

**a) Bukás-előrejelző modell.** 5 változócsoport × 2 modell × 2 célváltozó; kiválasztás 2018–2020-on, egyetlen ellenőrzés 2021–2026-on. A győztes a Campbell-féle változókra épülő logit:

| | 2018–2020 (kiválasztás) | 2021–2026 (ellenőrzés) |
|---|---|---|
| A nagy bukás napon belüli rangsorolása (AUC) | 0,69 | **0,52** |
| Nettó a legkockázatosabb 30% kihagyásával | +6,87% → +7,32% | +0,88% → +1,07% (nem szignifikáns) |

Az új adaton, minden napot nézve, mind a hét ellenőrzött modell 0,51–0,53 közé esett. A fundamentális pontszámon felül tehát nincs érdemi papírszintű előrejelző erő. Maga a pontszám viszont 14,6%-ról 11,1%-ra csökkenti a nagy bukások arányát.

**b) Figyelmeztető SEC-beadványok** (késés, kivezetési figyelmeztetés, hibás beszámoló az elmúlt 12 hónapban):

| | Nagy bukás: jelzett / többi papír | Nettó a jelzettek nélkül | A változás 95%-os hibahatára |
|---|---|---|---|
| 2013–2020, minden nap | 4,1% / 2,6% | +6,38% → +6,50% | [−0,18; +0,46] szp. |
| 2021–2026, minden nap | 13,3% / 10,6% | +0,88% → **+1,26%** | [**+0,10; +0,79**] szp. |
| 2021–2026, VIX-jel | 9,0% / 8,3% | +3,14% → +3,27% | [−0,12; +0,63] szp. |

Kicsi, de az irodalommal egyező hatás. A VIX-jeles napokon nem igazolt. 13 figyelmeztetést néztünk meg, ezért óvatosan kezelendő. A tágabb szabály (hat jelzés, köztük kibocsátás, részvényösszevonás és 5 USD alatti ár, 2013–2020 alapján kiválasztva) 2021–2026-on nem volt szignifikáns, és a lista első 10 papírján rontott.

**c) Szétosztás** (2021–2026, VIX-jeles napok, véletlen kosarak, 2000 USD / papír):

| Kosár | Legrosszabb 5% | Legrosszabb 1% |
|---|---|---|
| 1 papír | −47% | −67% |
| 5 papír, egy napon | −19% | −32% |
| 10 papír, egy napon | −15% | −24% |
| 20 papír, egy napon | −13% | −20% |
| 10 papír, 5 különböző hónapban | −10% | −17% |
| 20 papír, 10 különböző hónapban | **−6%** | **−10%** |

Az átlagos eredmény közben nagyjából azonos (egy napon +2,1%, hónapokra osztva +1,6%; az eltérés a napok és hónapok eltérő súlyozásából adódik). A volatilitás szerinti súlyozás alig segített.

**d) Mikor, nem melyik.** A nagy bukások aránya a belépés hónapjától függően 2% és 41% között mozgott. Utólag nézve a belépés hónapja jobban megmagyarázza a bukást (AUC 0,70), mint bármelyik papírszintű modell előre (0,52). Ez utólagos szám, nem előrejelzés, de megmutatja, hogy a bukások jórészt közös piaci eredetűek. A legrosszabb jeles hónapok: 2021. november és 2022 eleje.

## 5. Mit nem próbáltunk még?

1. **Könyvvizsgálói figyelmeztetés (going concern) a 10-K szövegében.** A legerősebb irodalmi jelölt a lottó-jellegű papírokra; ingyenes, de a teljes jelentések szövegét le kell tölteni.
2. **Az éves jelentés szövegének változása** (Lazy Prices). Ugyanaz a letöltés kell hozzá.
3. **Pánik és elhúzódó medvepiac megkülönböztetése.** A 2022-es veszteségek miatt itt lehet a legtöbb nyereség, de kevés a független epizód, ezért könnyű túlilleszteni.

## Korlátok

Csak ma is jegyzett cégek (a csődök hiányoznak, így a valódi bukási arány magasabb). A cikkek összeomlás-definíciói eltérnek a miénktől, az AUC-k ezért csak nagyságrendileg vethetők össze. A [K] jelű forrásokat idézés előtt teljes szöveggel ellenőrizni kell. A 2021 utáni éveket a projekt korábbi fejlesztései már látták. Kód: `research/crash_*.py`, `research/stop_*.py`.
