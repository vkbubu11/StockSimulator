# Telefonos adatkapcsolat · v1

Csak olvas: a helyi próbakereskedési naplót, az utolsó előszűrést és a mentett futásokat adja át. Nem tölt le semmit, nem ír a naplóba, nem küld megbízást.

## Indítás

```sh
python -m api.server --new-token   # belépési kód, 30 napig érvényes, csak egyszer látható
python -m api.server               # http://127.0.0.1:8520
```

A kiszolgáló **csak erről a számítógépről** érhető el. A telefonhoz HTTPS-t adó köztes szolgáltatás kell elé, például `tailscale serve 8520`. Ezt a felhasználó állítja be. Ne nyiss portot az internet felé.

## Belépés

- Minden kérés fejléce: `Authorization: Bearer <kód>`. A kód címben (URL) nem fogadható el.
- A `data/api_sessions` mappában a fájl neve a kód lenyomata, a tartalma csak a lejárat. Új kód készítése a régit azonnal érvényteleníti. Sérült fájl nem ad hozzáférést.
- `DELETE /v1/session`: kijelentkezés, a kód ezután nem használható. Csak a saját munkamenetet zárja le, egy közben készült újat nem.
- A kiszolgáló nem naplóz címet és fejlécet. Minden válasz `Cache-Control: no-store`.

| Állapotkód | `error` | Teendő a telefonon |
|---|---|---|
| 401 | `unauthorized` | adatok törlése, belépő képernyő |
| 401 | `expired` | ugyanaz, új kód kell |
| 400 / 404 | `bad_request` / `not_found` | hibás kérés |
| 500 | `internal` | újrapróbálás |

## Végpontok

| GET | Paraméter | `kind` | Tartalom |
|---|---|---|---|
| `/v1/decision` | – | `paper` | a legutóbbi lezárt nap próbakereskedési döntése |
| `/v1/candidates` | – | `scan` | a szűrőkön átmenő cégek; **nem vételi jelzés** |
| `/v1/portfolio` | – | `paper` | a próbaszámla egyetlen pozíciója és a lezárt próbák száma |
| `/v1/simulation` | `strategy`, `period` | `history` | mentett múltbeli futás |
| `/v1/widget` | `area`, `strategy` | a nézeté | csak a kiválasztott widget egy sora |

`strategy`: `adaptive30`, `base`, `adaptive`, `fixed30`. `period`: `main`, `early`. `area`: a Swift `Area` értékei. Ismeretlen vagy ismételt paraméter: 400.

## Közös mezők

| Mező | Jelentés |
|---|---|
| `version` | 1. Más értéket a kliens utasítson el |
| `state` | `fresh`, `partial` (hiányos vagy nem igazolható lefedettség), `stale`, `missing`, `archived` |
| `strategy_id` | a próbakereskedésnél a fagyasztott szabály lenyomata, mentett futásnál a neve |
| `source` | az adatforrás fájlneve |
| `updated`, `valid_until` | UTC idő vagy `null`. Vétel csak a következő nyitásig érvényes, más adat a következő zárásig |
| `message` | megjelenítendő magyarázat vagy `null` |
| `warning` | **kötelezően megjelenítendő** figyelmeztetés a hiányos vagy nem igazolható lefedettségről, vagy `null`. A widget is megkapja |
| `session_expires` | a belépés lejárata. A kliens ekkor hálózat nélkül is törölje az adatot |
| `data` | a nézet adata, hiányzó forrásnál `null` |

A kliens a `valid_until` után **akkor is elavultnak** mutatja az adatot, ha nem éri el a számítógépet.

A próbaszámla `position.status` mezője:

| `status` | Jelentés | `state` |
|---|---|---|
| `planned` | a mai döntés vétele, a nyitás előtt | a napi döntésé, a figyelmeztetéssel együtt |
| `unconfirmed` | a nyitás elmúlt, de a napló még nem igazolja a vételt | mindig `stale` |
| `held` | egy későbbi naplósor igazolja a nyitott pozíciót | `fresh`, vagy `stale`, ha a napló nem a legutóbbi napé |

Ha a nyitás előtt a döntés forrása nem igazolható (például újrafutott az előszűrés), a vételt a portfólió és a widget sem mutatja.

A jelöltlistában a `signal_day` csak akkor nem `null`, ha a fagyasztott szabály naplósora pontosan ebből az előszűrésből készült. Hibás dátumú, eltérő beállítású vagy lezáratlan előszűrésnél a válasz `missing`.

Példaválaszok minden állapotra: `api/fixtures/`. A `tests/test_api.py` és a Swift-teszt ugyanezeket használja.
