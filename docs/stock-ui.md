# StockSimulator – Eredménytár

A szokásos indítóval vagy a projekt gyökeréből a `python -m streamlit run app.py` paranccsal nyitható meg. A bal oldali Munkaterület menüben válthatsz az új kezdőképernyő és a korábbi funkciók között.

Az önálló [StockSimulator.html](../StockSimulator.html) letöltés után böngészőben, hálózat nélkül is használható. A négy stratégia és a két időszak a korábbi Adaptive visszateszt mentett eredménye. Az új futtatások nem írják át ezt a pillanatképet.

- Az Áttekintés grafikonján válassz mutatót, majd mutass a görbére a napi értékért.
- Az Ügyletek lapon keress részvénykódra, szűrj veszteség szerint vagy válassz egy sort a részletekhez. A CSV a teljes szűrt listát tartalmazza.
- Az Összehasonlítás lapon a stratégia nevével térhetsz vissza a részletes nézethez.

A találat bruttó 10%-os célár elérését jelenti. A számlagörbe oldalanként 0,1% díjat tartalmaz, és az utolsó ügylet zárásáig tart. A két időszakot a szabályok kiválasztásához is felhasználtuk.
