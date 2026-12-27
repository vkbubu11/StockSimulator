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
- A `data/api_session.json` csak a kód lenyomatát és a lejáratát tárolja. Új kód készítése a régit azonnal érvényteleníti.
- `DELETE /v1/session`: kijelentkezés, a kód ezután nem használható.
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
| `message` | megjelenítendő magyarázat, benne a lefedettségi figyelmeztetéssel |
| `data` | a nézet adata, hiányzó forrásnál `null` |

A kliens a `valid_until` után **akkor is elavultnak** mutatja az adatot, ha nem éri el a számítógépet. Ha a napi döntés elrejt egy vételt (lejárt, vagy újrafutott az előszűrés), azt a portfólió és a widget sem mutatja.

Példaválaszok minden állapotra: `api/fixtures/`. A `tests/test_api.py` és a Swift-teszt ugyanezeket használja.
