# Ne a bukót keressük, a kárt korlátozzuk

**Nem, a mai tudás szerint nem lehet előre megbízhatóan kiszűrni, melyik részvény lesz a kevés nagy bukó egyike.** A legjobb kutatási modellek főleg azt ismerik fel, hogy egy papír erősen ingadozik, ez a stratégia viszont eleve csak ilyeneket vesz. A saját modellünk friss adaton 0,52-es pontszámot ért el egy olyan skálán, ahol 0,50 a pénzfeldobás. A legjobban alátámasztott védelem ezért nem egy jobb szűrő, hanem a **sok kis tétel, több papírra és több időpontra elosztva, pánikonként korlátozott összeggel**. Saját mérésünkben minden huszadik véletlen kosár legalább 47%-ot bukott, ha egyetlen papírból állt, 15%-ot, ha tíz papírt vett egy napon, és csak 6%-ot, ha húsz papírt tíz hónapra elosztva. Ez nem csökkenti a bukók számát, csak azt, mennyit árt egy-egy bukó vagy egy-egy rossz hónap. A kivárás (ne az első pániknapon vegyünk) ígéretes, de nem bizonyított: az előre, szigorúan kiválasztott várakozási szabály 2021–2026-ban megbukott, és az eredmény azon is múlik, pontosan melyik napon lépünk be. A saját számok nem lektoráltak, és csak ma is jegyzett cégekből készültek, ezért a valóságnál valószínűleg szebbek.

**Hogyan olvassa.** A *VIX* az amerikai tőzsde „félelemindexe”: az S&P 500 várt ingadozását méri, pánikban megugrik. *Jelzőnapnak* azt a napot hívjuk, amikor legalább 24,5. *Epizódnak* az egymáshoz közeli jelzőnapok egy csoportját nevezzük, vagyis nagyjából egy pánikot. *Nagy bukás*: a papír nem érte el a +10%-ot, és a végén több mint 30%-os mínuszban volt. A *95%-os hibahatár* azt a sávot adja meg, amelyben a valódi hatás nagy valószínűséggel van; ha a sávban benne van a nulla, a hatás lehet puszta véletlen is. A „saját mérés” ennek a projektnek az eredménye. A „csak kivonat” azt jelenti, hogy a forrásból csak absztraktot, keresési részletet vagy másodlagos összefoglalót láttunk; ezeket idézés előtt ellenőrizni kell. A többi forrásnak a lényeges részeit olvastuk, nem feltétlenül az egészet.

## A 88%-os találati arány nagyrészt a +10%-os célból következik

A magas találati arány önmagában nem ügyesség. Egy egyszerű szimulációban, ahol az árfolyam teljesen véletlenszerűen mozog, évi 80%-os ingadozás mellett is **az ügyletek 82%-a eléri a +10%-ot** 126 nap alatt, a többi átlagosan 47%-ot bukik, és a végeredmény nulla ([saját szimuláció](../research_notes/Nagyot%20buk%C3%B3%20r%C3%A9szv%C3%A9nyek%20el%C5%91rejelz%C3%A9se/loss_containment.md)). A korai eladás sok kis nyereséget és kevés nagy veszteséget gyárt. Nagyjából 0,9%-os oda-vissza díjjal és 40%-os átlagos bukással a nullszaldóhoz körülbelül 82%-os találati arány kell. 88%-nál ügyletenként mintegy +3,1% marad, 85%-nál +1,6%, 80%-nál már −0,9% ([saját számítás](../research_notes/Nagyot%20buk%C3%B3%20r%C3%A9szv%C3%A9nyek%20el%C5%91rejelz%C3%A9se/loss_containment.md)). **A teljes előny tehát néhány százalékpontnyi találati arányon múlik.**

Egy 1926–2013-as amerikai vizsgálat ugyanezt mutatja valódi részvényeken. A korábbi nagy veszteseknél a +10%-os kiszállás a havi átlaghozamot +0,24%-ról −0,42%-ra vitte, miközben a legrosszabb hónap maradt −39% körül ([Han, Zhou, Zhu, munkaanyag](https://forum.valuepickr.com/uploads/short-url/pZjwmAYhGmHwiZhz9LPbZW5yR6r.pdf)). A tanulmány eredetileg shortolásra készült, és nem pániknapokat vizsgált, ezért csak közvetett bizonyíték.

Az előnyt a pánik adja. Az 1998–2012-es éveket a fejlesztés során korábban nem használtuk, így ezek független próbát jelentenek. A VIX-jel mind a négy korszakban jobb volt, mint a többi nap:

| Korszak (gyenge cégek kiszűrése nélkül) | Nettó / ügylet, VIX ≥ 24,5 | Nettó / ügylet, VIX < 24,5 | Célt elérte (jel / nincs jel) | Nagy bukás (jel / nincs jel) |
|---|---|---|---|---|
| 1998–2003 | +3,7% | −4,0% | 90% / 77% | 7,1% / 17,1% |
| 2004–2012 | +3,9% | −2,8% | 87% / 76% | 5,7% / 15,5% |
| 2013–2020 | +6,9% | +1,0% | 94% / 84% | 2,3% / 10,5% |
| 2021–2026 | +1,6% | −3,0% | 87% / 80% | 10,1% / 16,3% |

Forrás: [saját mérés](../research_notes/Nagyot%20buk%C3%B3%20r%C3%A9szv%C3%A9nyek%20el%C5%91rejelz%C3%A9se/own_measurements.md). Ehhez a táblázathoz nem készült hibahatár. Figyelmeztető, hogy a legutóbbi korszak előnye a legkisebb.

## Papírszinten a modellek alig verik a pénzfeldobást

A modelleket az *AUC* nevű pontszámmal mérik. Ez azt mutatja meg, milyen eséllyel kap egy véletlenül választott bukó papír magasabb kockázati pontot, mint egy véletlenül választott nem bukó: 0,50 a pénzfeldobás, 1,00 a tökéletes.

A kutatás látszólag ellentmondásos. Az összes amerikai részvényen egy gépi tanulásos modell **0,775**-öt ért el a havi 20%-nál nagyobb esésekre ([Yang 2022, munkaanyag](http://www.aeaweb.org/conference/2023/program/paper/r7H9itiF)). Ahol viszont az összeomlást az adott papír saját szokásos ingadozásához mérték, a legjobb eredmény csak **0,563, az éves jelentés szövegével együtt 0,571** lett ([Kaya és társai 2025, lektorált](https://www.econstor.eu/bitstream/10419/319309/1/JBFA_JBFA12831.pdf)). Opciós árakból 21 napra 0,59–0,62 jött ki ([Li, Wang 2026, nem lektorált](https://arxiv.org/pdf/2608.26115)). A különbség fő oka valószínűleg az, hogy a nyugodt és a vad papírokat könnyű szétválasztani. Yang modelljében is az egyedi ingadozás volt a legfontosabb jel.

Ezt a könnyű jelet a stratégia már elhasználta, hiszen csak legalább 80%-os éves ingadozású papírt vesz. Szimulációnkban a valódi ingadozás tökéletes ismerete az összes részvényen 0,65–0,69-es AUC-t adott, a vad papírok között viszont csak 0,50–0,57-et ([saját szimuláció](../research_notes/Nagyot%20buk%C3%B3%20r%C3%A9szv%C3%A9nyek%20el%C5%91rejelz%C3%A9se/predictability_limits.md)). A valós próba ugyanezt mutatta: a legjobb modellünk a kiválasztáshoz használt 2018–2020-as adaton 0,69-et, **az új, 2021–2026-os adaton 0,52-t** ért el. A legkockázatosabbnak jelzett 30% kihagyása az ügyletenkénti nettót +0,88%-ról +1,07%-ra vitte, ami nem szignifikáns, vagyis a véletlentől nem különböztethető meg ([saját korábbi mérés](../irodalomkutatas.md)). Nem találtunk olyan tanulmányt, amely pontosan ezt a helyzetet, a pániknapon vett, nagyon ingadozó papírokat vizsgálná.

Pánikban a szűrés ráadásul vissza is üthet. 2009 márciusa és májusa között a piac 26%-ot, a korábbi legnagyobb vesztesek csoportja 163%-ot emelkedett ([Daniel, Moskowitz](https://business.columbia.edu/sites/default/files-efs/pubfiles/4607/mom11.pdf)). A pénzügyileg gyenge cégek szokásos lemaradása piaci visszaesésben nem érvényesül ([Eisdorfer, Misirli 2020, csak kivonat](https://econpapers.repec.org/RePEc:inm:ormnsc:v:66:y:2020:i:6:p:2452-2473)). Aki a legijesztőbb papírokat kidobja, a legnagyobb visszapattanók egy részét is kidobja.

### Csoportokat lehet szűrni, egyes cégeket nem

Léteznek valóban veszélyes csoportok. A már használt fundamentális pontszám a leggyengébb 30% kihagyásával a nagy bukások arányát 14,6%-ról 11,1%-ra vitte az összes napon ([saját korábbi mérés](../irodalomkutatas.md)). 2021–2026 jelzőnapjain 11,1%-ról 9,8%-ra csökkent az arány, a nettó pedig +0,9%-ról +2,1%-ra nőtt; ehhez az összevetéshez nincs hibahatár ([saját mérés](../research_notes/Nagyot%20buk%C3%B3%20r%C3%A9szv%C3%A9nyek%20el%C5%91rejelz%C3%A9se/own_measurements.md)). Ez hasznos, de a bukók többsége bent marad.

Az irodalom legerősebb további jelei sem egyedi jóslatok. Azoknak a cégeknek, amelyeknél a könyvvizsgáló először kérdőjelezte meg a fennmaradást, 44%-a egy éven belül csődbe ment vagy kikerült a tőzsdéről, ám ezek apró cégek voltak 1993–2007-ből ([Kausar, Kumar, Taffler, 2013-as változat](https://www.efmaefm.org/0EFMAMEETINGS/EFMA%20ANNUAL%20MEETINGS/2013-Reading/papers/EFMA2013_0513_fullpaper.pdf)). A nagyon drágán kölcsönözhető, vagyis shortolók által erősen keresett részvények, ahol a díj évi 50% feletti, kockázattal igazítva évi mintegy 81%-kal maradtak el ([Daniel, Klos, Rottke 2025, munkaanyag](https://pure.uva.nl/ws/files/276337956/ssrn-5673691.pdf)). Ennek a díjnak azonban nincs ingyenes múltbeli adatsora, és a 2008–2009-es fordulatkor éppen ezek a papírok ugrottak nagyot ([Engelberg és társai, 2020-as vázlat](https://uncipc.org/wp-content/uploads/2021/05/The-Loan-Fee-Anomaly.pdf)). Egyik jelet sem próbáltuk ki ezen a stratégián. A már mért SEC-figyelmeztetések a VIX-jeles napokon nem hoztak igazolt javulást ([saját korábbi mérés](../irodalomkutatas.md)).

## A bukások egyszerre jönnek, de a jó napot sem tudjuk biztosan

A nagy bukások aránya a belépés hónapjától függően **2% és 41% között** mozgott 2021–2026-ban. Utólag a belépés hónapja jobban magyarázta a bukást (AUC 0,70), mint bármely papírszintű modell előre ([saját korábbi mérés](../irodalomkutatas.md)). A „mikor” tehát többet számít, mint a „melyik”. Ebből még nem következik, hogy a „mikor” előre látható.

A pánik eleje valóban rosszabbnak tűnik. Az epizódok első jelzőnapján vett átlagos kosár 1998–2012-ben −3,3%-ot, 2013–2026-ban −0,3%-ot hozott, a 40. jelzőnap után vettek viszont +5,8, illetve +5,6%-ot. A késői napok azonban csak 10, illetve 4 hosszú epizódból származnak ([saját mérés](../research_notes/Nagyot%20buk%C3%B3%20r%C3%A9szv%C3%A9nyek%20el%C5%91rejelz%C3%A9se/own_measurements.md)). A magyarázat hihető: a befektetők az ingadozás megugrására eleinte túl gyengén reagálnak ([Lochstoer, Muir 2022, csak kivonat](https://econpapers.repec.org/RePEc:bla:jfinan:v:77:y:2022:i:2:p:1055-1096)).

A szabállyá alakítás viszont megbukott. Huszonöt időzítési szabályból kizárólag 1998–2012 alapján választottunk egyet: akkor vegyünk, ha az utolsó 63 kereskedési napból legalább 30 jelzőnap volt. A kiválasztási időszakban ez természetesen jól mutatott, **2021–2026-ban viszont nem működött.** Az alábbi táblázat a kudarcokat is mutatja; a változást az összes jelzőnaphoz mérjük, napi átlagokból, a gyenge cégek kiszűrése nélkül:

| Szabály és időszak | Nettó változása (százalékpont) | 95%-os hibahatár | Nagy bukás aránya | Értékelés |
|---|---|---|---|---|
| 30+ jelzőnap, 2013–2020 | +0,8 | [+0,2; +3,0] | 3,6% → 2,4% | bevált |
| **30+ jelzőnap, 2021–2026** | **−0,6** | **[−2,9; +4,5]** | **11,1% → 12,0%** | **nem vált be** |
| 30+ jelzőnap, 2013–2026 együtt | +0,3 | [−1,9; +3,0] | 7,3% → 6,8% | nem igazolt |
| VIX ≥ 30, 2004–2012 | −0,1 | [−5,1; +1,6] | 7,5% → 7,5% | nem segített |
| VIX ≥ 30, 2013–2026 | +1,5 | [+0,2; +2,3] | 7,3% → 5,2% | javított |
| VIX ≥ 30, 2013–2026, gyenge cégek nélkül | +0,9 | [−0,8; +1,9] | 5,7% → 4,2% | nem igazolt |
| VIX ≥ 30, 1998–2026, 44 epizód | +0,9 | [+0,03; +2,1] | −1,4 százalékpont | gyenge jel |
| VIX legalább 15%-kal a 20 napos csúcsa alatt, 1998–2026 | +0,4 | [−0,5; +1,1] | −0,7 százalékpont | nem igazolt |

Forrás: [saját mérés](../research_notes/Nagyot%20buk%C3%B3%20r%C3%A9szv%C3%A9nyek%20el%C5%91rejelz%C3%A9se/own_measurements.md). A VIX ≥ 30 a legígéretesebb, de nem ezt választotta volna az előre rögzített eljárás: a jelzőnapok kevesebb mint felét tartotta meg, és 2004–2012-ben semmit sem tett hozzá. Sok szabályt néztünk meg, ezért néhány véletlenül is jónak látszik; a hibahatárok ezt nem veszik figyelembe. A csúcstól visszaeső VIX egy korábbi, csak 2013–2026-os számításban még biztatónak tűnt ([saját piaci elemzés](../research_notes/Nagyot%20buk%C3%B3%20r%C3%A9szv%C3%A9nyek%20el%C5%91rejelz%C3%A9se/market_regime.md)), a hosszabb mintán már nem igazolódott. Az S&P 500 200 napos átlagára épülő szűrő sem segített.

Az általános piaci előrejelzők sem adnak kapcsolót. A vállalati kötvények kockázati felára 1–3 hónapra javította a medvepiacok előrejelzését ([Chen, Chen, Chou 2013](https://mpra.ub.uni-muenchen.de/49093/1/MPRA_paper_49093.pdf)), de a saját ellenőrzésünkben a felár tágulása a jelzőnapokon nem választotta el a jó és a rossz belépést. 1990 óta csak három elhúzódó medvepiac volt, mindegyik más gazdasági háttérrel ([saját piaci elemzés](../research_notes/Nagyot%20buk%C3%B3%20r%C3%A9szv%C3%A9nyek%20el%C5%91rejelz%C3%A9se/market_regime.md)). Ennyi esetből egyetlen szabály sem igazolható.

Pillanatkép, nem tanács: 2026. december 15-én a VIX 25 körül áll, és az utolsó 63 napból 12 volt jelzőnap ([saját mérés](../research_notes/Nagyot%20buk%C3%B3%20r%C3%A9szv%C3%A9nyek%20el%C5%91rejelz%C3%A9se/own_measurements.md)). A jel tehát él, de a VIX ≥ 30 és a 30 napos feltétel sem teljesül.

## A szétosztás a legerősebb védelem, mert nem kell hozzá jóslat

Ha nem tudjuk, melyik papír és melyik hónap lesz rossz, egyikre sem szabad sokat tenni. Véletlen kosarakkal, 2021–2026 jelzőnapjain ezt mértük:

| Kosár | 20 kosárból 1 ennél is rosszabb | 100 kosárból 1 ennél is rosszabb |
|---|---|---|
| 1 papír | −47% | −67% |
| 10 papír, egy napon | −15% | −24% |
| 20 papír, egy napon | −13% | −20% |
| 10 papír, 5 hónapra osztva | −10% | −17% |
| **20 papír, 10 hónapra osztva** | **−6%** | **−10%** |

Forrás: [saját korábbi mérés](../irodalomkutatas.md). Az átlagos eredmény közben alig változott (+2,1%, illetve +1,6%). A számok egyetlen korszakból származnak, de éppen abból, amelyikben a legtöbb jelzőnapi nagy bukás volt. Tíz papírról húszra lépni ugyanazon a napon keveset ér, az időbeli szétosztás sokat, mert a bukások jórészt közös piaci okból, egyszerre érkeznek. A hasonló, visszapattanásra építő profi stratégiák is sok kis tételre és rövid tartásra támaszkodnak. Egy 1998–2010-es, több száz papíros, shortoló oldallal is rendelkező változat legrosszabb napja −3,9% volt, költségek nélkül ([Nagel, 2011-es vázlat](https://static1.squarespace.com/static/5e6033a4ea02d801f37e15bb/t/5f5aac1e68856c4ec5b39d6c/1599777823238/Nagel_LiqSupply_9a.pdf)). A csak vételi változat ennek legfeljebb egy részét tudja átvenni.

### Egy pánikon belül sem érdemes mindent egyszerre elkölteni

A 44 epizódot egyenként vizsgálva jól látszik, mennyit számít a belépés módja. A be nem fektetett pénz itt nem kamatozik:

| Belépés | Befektetett epizód | Átlag / epizód, 1998–2012 | Átlag / epizód, 2013–2026 | Átlag, összesen | Legrosszabb epizód |
|---|---|---|---|---|---|
| Minden pénz az 1. jelzőnapon | 44 | −3,3% | −0,3% | **−1,6%** | **−26,9%** |
| Minden a 4. jelzőnapon | 30 | −0,1% | +0,8% | +0,4% | −19,7% |
| Minden a 6. jelzőnapon | 27 | +1,6% | +1,7% | +1,6% | −18,4% |
| Minden a 11. jelzőnapon | 23 | −1,7% | +0,1% | −0,6% | −25,9% |
| Minden az első VIX ≥ 30 napon | 24 | +1,5% | +1,0% | +1,2% | −16,9% |
| **Ötödrészek az 1., 6., 11., 16., 21. jelzőnapon** | 44 | −0,7% | +0,8% | **+0,2%** | **−11,9%** |

Forrás: [saját mérés](../research_notes/Nagyot%20buk%C3%B3%20r%C3%A9szv%C3%A9nyek%20el%C5%91rejelz%C3%A9se/own_measurements.md), hibahatár nélkül. **A 6. nap jónak, a 11. nap megint rossznak látszik.** Az ilyen ugrálás inkább véletlenre, mint törvényszerűségre utal, ezért a 6. napot nem szabad szabálynak tekinteni. Az ötödölés nem a legjobb átlagot adja, hanem a legrosszabb kimenetelt csökkenti kevesebb mint a felére. Ennek egy része egyszerűen abból adódik, hogy rövid pánikban a pénz egy része készpénzben marad. Az eredmény illik a széles piacra vonatkozó kutatáshoz: az azonnali befektetés az esetek 68%-ában nyert a háromhavi részletekben történővel szemben, a legrosszabb esetekben viszont a részletekben vásárlás járt jobban ([Vanguard 2023](https://corporate.vanguard.com/content/dam/corp/research/pdf/cost_averaging_invest_now_or_temporarily_hold_your_cash.pdf)).

A részleteket új papírokra kell osztani, nem ugyanannak az eső papírnak az átlagolására, mert az éppen a −40% felé tartó cégekbe tenne több pénzt. A tétel mérete se a mért 88%-ra épüljön. Abban a szélsőséges esetben, ha minden pozíció együtt nyerne vagy bukna, a hosszú távú növekedéshez elméletileg legjobb tét 88%-os találati aránynál a tőke 83%-a, 85%-nál 43%-a, 82%-nál nulla ([saját számítás](../research_notes/Nagyot%20buk%C3%B3%20r%C3%A9szv%C3%A9nyek%20el%C5%91rejelz%C3%A9se/loss_containment.md)). **Három százalékpont tévedés megfelezi az indokolt tétet.** A mért legrosszabb hónapban, 41% bukóval, a befektetett pénz vesztesége nagyjából 11% lenne; ha csak a tőke fele dolgozik, a számlán ez körülbelül 6% ([saját becslés](../research_notes/Nagyot%20buk%C3%B3%20r%C3%A9szv%C3%A9nyek%20el%C5%91rejelz%C3%A9se/loss_containment.md)).

Józan kiinduló keret ebből: papíronként a stratégia tőkéjének 2–5%-a, idővel legalább 15–20 papír, és egy pánikra legfeljebb a tőke harmada-fele. Ezek mérlegelésen alapuló értékek, nem kimért optimumok. Kis számlán ütköznek a díjjal: a 7 dolláros minimum miatt nagyjából 1556 dollár alatt drágul a megbízás, húsz darab 2000 dolláros tételhez pedig 40 000 dollár kell. Kevesebb pénznél inkább egy-egy pánikban legyen kevesebb papír, ne apróbbak a tételek.

## A stop, az opció és a kiszállási trükkök más árat kérnek

**Stop-loss**, vagyis automatikus eladás bizonyos esésnél: tizennégy kipróbált változatunkból egyik sem javított ([saját korábbi mérés](../irodalomkutatas.md)). Az elmélet szerint a stop ott segít, ahol az ármozgás folytatódik, visszapattanásnál árt ([Kaminski, Lo, csak kivonat](https://dspace.mit.edu/handle/1721.1/114876)). Van ellenérv: egy 2023-as cikk szerint a lottószerű részvényeknél javította a kockázathoz mért hozamot, főleg eső piacon ([Global Finance Journal, csak kivonat](https://ideas.repec.org/a/eee/glofin/v56y2023ics1044028322000503.html)). Az a vizsgálat azonban nem pániknapi vételekről szólt.

A **kiszállási szabályok** átalakítják a kockázatot, de nem tüntetik el. Harmincöt változatot néztünk meg; a lényegesek a jelzőnapokon, a gyenge cégek nélkül:

| Szabály | Nettó 2013–2020 | Nettó 2021–2026 | Nagy bukás 2021–2026 | Átlagos tartás 2021–2026 | Nettó / tartási nap 2021–2026 |
|---|---|---|---|---|---|
| +10%, 126 nap (mostani) | +7,6% | +3,1% | 8,5% | 28 nap | 0,11% |
| +10%, 189 nap | +8,3% | +3,2% | 8,3% | 37 nap | 0,09% |
| +10%-ról 0%-ra csökkenő cél | +7,3% | +3,6% | 7,3% | 25 nap | 0,14% |
| 21 nap után eladás, amint a mínusz legfeljebb 20% | +4,5% | +2,2% | 1,5% | 14 nap | 0,16% |

Forrás: [saját mérés](../research_notes/Nagyot%20buk%C3%B3%20r%C3%A9szv%C3%A9nyek%20el%C5%91rejelz%C3%A9se/own_measurements.md), hibahatár nélkül; az utolsó oszlop a két átlag hányadosa, saját számítás. Az utolsó sor tanulságos: **a nagy bukások szinte eltüntethetők, de ügyletenként az eredmény 30–40%-a is velük megy.** Tartási napra vetítve ez a szabály nem rosszabb, de ez csak akkor ér valamit, ha a felszabaduló pénzre azonnal akad ugyanilyen jó vétel, és ezt nem teszteltük. A csökkenő cél biztosításszerű: a jelzőnapokon 2021–2026-ban 0,5 százalékpontot javított, 2013–2020-ban 0,3-at, 1998–2012-ben (szűrő nélkül) 0,1–0,2-et rontott. A hosszabb tartás mind a négy korszakban kissé emelte az ügyletenkénti eredményt, de tovább köti le a pénzt, és a bukók arányát alig érinti.

**Vásárolt védelem**: 80%-os ingadozásnál egy féléves eladási opció, amely 20%-os esés alatt véd, elméletileg a pozíció mintegy 10,8%-ába kerül, miközben az ügylet legfeljebb 9,1%-ot hozhat nettóban ([saját számítás, valós ajánlatok nélkül](../research_notes/Nagyot%20buk%C3%B3%20r%C3%A9szv%C3%A9nyek%20el%C5%91rejelz%C3%A9se/loss_containment.md)). Indexre kötött opcióval is többnyire rosszabbul jár az ember, mint ha egyszerűen kevesebb részvényt tart ([AQR, csak kivonat](https://www.aqr.com/insights/research/white-papers/pathetic-protection-the-elusive-benefits-of-protective-puts)), és az index az egyedi cégösszeomlás ellen nem is véd. A félretett készpénz olcsóbb fedezet.

## A saját számokat kedvező becslésnek kell tekinteni

A legnagyobb hiba ismert irányú: **csak ma is jegyzett cégek szerepelnek a mintában**, tehát a csődbe ment és kivezetett papírok, éppen a legrosszabb esetek, hiányoznak. Ez a régi korszakokat valószínűleg erősebben szépíti. A nullszaldó és a 88% között csak néhány pont van, ezért már kevés hiányzó csőd is érdemben csökkentheti az előnyt. A pontos mértéket kivezetett cégeket is tartalmazó adatbázis nélkül nem tudjuk.

A második korlát a kevés független eset. A sok tízezer ügylet mögött az epizód határának meghúzásától függően csak 44 pánik áll 1998 óta, vagy még kevesebb. A 2021–2026-os éveket a korábbi fejlesztés már látta, így azok nem számítanak teljesen tiszta próbának. Az epizódos, a kiszállási és a korszakos táblázatokhoz nincs hibahatár, ezért azok leírások, nem bizonyítékok.

## Következtetés

A kérdés megfordult. Nem az a feladat, hogy megtaláljuk a tizenkét rossz papírt száz közül, hanem hogy a számla elbírja, ha egy rossz hónapban negyven lesz belőlük. Az első jóslást igényel, amelyre sem a kutatás, sem a saját mérés nem talált használható eszközt. A második csak fegyelmet: tételméretet, pánikonkénti keretet és több belépési napot. A fundamentális szűrő megtartása mellett ez a legjobban megalapozott csomag, azzal a kikötéssel, hogy a kárt korlátozza, a nyereséget nem garantálja.

A magasabb VIX és a kivárás legfeljebb a részletek elosztását befolyásolhatja, például úgy, hogy nyugtalanabb piacon nagyobb részlet megy be; teljes be- vagy kikapcsolónak egyik sem elég erős. Ezen az sem segít, ha ugyanazon az adaton újabb szabályokat keresünk. Két dolog változtathatná meg a képet: egy kivezetett cégeket is tartalmazó adatbázis, amely megmutatná a valódi bukási arányt, és olyan új információ, amely nem az ingadozást méri újra, hanem a cég fennmaradásáról szól. Ez a jelentés módszerekről szól, nem személyre szabott befektetési tanács.
