# Korlátozott tőkéjű visszateszt

A `portfolio.engine.simulate` a `select_snapshot` által már rangsorolt
vételi jelölteket fogadja. A megfigyelési lista nem vételi jel.

```python
from portfolio.engine import simulate
from strategy.config import StrategyConfig

result = simulate(
    signals, prices, calendar, market_end, initial_cash=10000,
    cfg=StrategyConfig(max_positions=3),
    sectors=sectors, sector_limit=1, max_correlation=0.75, lookback=63,
)
print(result["total_return"], result["max_drawdown"], result["mean_exposure"])
```

- A signals naphoz rendelt rendezett tickerlista. Az első nap a kezdő
  egyenleg napja. Az utolsó napra eső döntés már nem teljesül a mintában.
- A prices tickerenként dátumindexelt, azonos módon korrigált Open, High,
  Low, Close oszlopokat tartalmaz. A calendar a teljes kereskedési naptár
  a legutolsó lehetséges lejáratig. A market_end az utolsó ismert zárás.
- A sectors tickerenkénti ágazat. A korlát az egy ágazatban egyszerre tartott
  cégek száma. A korrelációs szűrő a döntésig ismert napi hozamok abszolút
  Pearson-korrelációját vizsgálja. Bekapcsolt szűrőnél hiányos adat kizáró ok.
- A vétel a következő nyitáskor történik. Az aznap befolyó eladási összeg
  csak a következő kereskedési napon használható. Nincs hitel vagy pótvétel.
- A daily napi záróértékeket tartalmaz. Az opening_capital a vételek utáni,
  eladások előtti bekerülési érték. A mean_exposure a záráskori részvényérték
  arányának átlaga, így a napon belül lezárt pozíciót nem méri.
  A max_drawdown a legnagyobb záróérték-visszaesés pozitív arányként.
- Az orders naplóban a flow már tartalmazza a díjat. A rejected napló
  az elutasítás okát adja meg. A futás végén nincs kényszereladás.
  Hiányzó záróárnál az utolsó ismert érték marad, a stale oszlop jelzi a
  papírt. Hiányzó lejárati ár esetén a pozíció zárolva marad. Ilyenkor
  a teljes hozam becslés, a stale_days és open_positions együtt értékelendő.
