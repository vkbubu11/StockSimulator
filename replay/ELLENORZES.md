# A szimulációs lejátszó független ellenőrzése (#74)

Ellenőrző: Claude, 2026-12-25. A lap állapota: `b3441b8`. Futtatás: `python replay/audit_player.py` (kb. 45 másodperc, Playwright és Chromium kell).

A program a várt pozíciókat, kötéseket, árakat és számlaértéket Pythonban számolja újra a beágyazott ügyletnaplóból és napi zárásokból, a lap függvényei nélkül. Ezt a képernyőn látható szöveghez hasonlítja. Az idő a böngésző virtuális óráján telik, ezért az ütem ezredmásodpercre ellenőrizhető.

| Vizsgálat | Mind a 8 futásban (2 időszak × 4 stratégia) |
| --- | --- |
| Számlaérték minden napon az ügyletekből | egyezik, eltérés < 0,000001 |
| 67–69 nap a teljes időszakból, köztük minden aznap nyitott és zárt ügylet napja | egyezik |
| 1×, 2×, 5×, 10× | pontosan 1000 / 500 / 200 / 100 ezredmásodpercenként lép |
| Ugyanaz a dátum a négy sebességen | azonos kártyák, pozíciók és kötések |
| Szünet, −1 nap, +1 nap | a nap megáll, oda-vissza lépés után azonos állapot |
| Szombati kezdőnap áthozott pozíciókkal | az első tőzsdenapon indul, az „áthozott” jelölés helyes |
| A kezdőnapon vett pozíció | nem számít áthozottnak |
| Zárónap | megáll, a nyitott pozíció megmarad, a +1 nap tiltott |
| Jövőbeli eladás rejtése | a megjelenített nap utáni összes ügylet, ár és számlaérték átírása nem változtat a képernyőn |
| Hálózati kérés vagy naplóírás | nincs |

Az ellenőrző érzékenysége: öt szándékos hibát (késő eladás, gyors ütem, téves „áthozott” jelölés, jövőbeli vétel, rossz hozamalap) külön-külön mind jelzett.

## Talált eltérés

**Stratégiaváltás után rövidebb maradhat a „teljes” időszak.** Ha a zárónap az előző stratégia utolsó napja, váltás után is az marad. Példa: Fix 30 (2026-07-23) után a Shield 60 is 2026-07-23-ig fut, pedig 2026-12-09-ig van adata. A kijelzett dátumok helyesek, a „Teljes időszak” gomb javítja. Javaslat: ha a korábbi zárónap az előző stratégia utolsó napja volt, váltáskor az új utolsó napja legyen az alapérték.

## Korlátok

- A beágyazott napi zárások egyezését az eredeti forrásadattal nem vizsgáltam, az a `replay/build_prices.py` bemenetét igényelné.
- A kötések ára és oka az archivált naplóból származik. Az ellenőrzés a megjelenítést igazolja, a stratégia hozamát nem.
- A #73 új futásait az elkészülésük után külön kell ellenőrizni.
