# Real-time separation of quick-rebound panics from prolonged bear markets

Notes compiled 2026-12-15. US equities, 1990–2026, long-only, free daily data.

**Evidence labels**
- **[FT]** = I read the relevant sections and tables of the full text (not necessarily the whole paper).
- **[PAGE]** = full web page read through a text-extraction tool, so figures come via that tool's summary.
- **[ABS]** = abstract, search snippet or secondary summary only. Check before quoting.
- **[OWN]** = calculated for these notes from Yahoo daily closes (^VIX, ^VIX3M, ^GSPC, ^IXIC, ^RUT, ^IRX, ^TNX), FRED, and the project's `data/crash_panel.parquet` and `data/prices_all.parquet`. Not peer reviewed. See "Method and limits of the own calculations" under Key Question 6.
- **IS / OOS** = in-sample / out-of-sample.

**Overall answer**
- No indicator was found that reliably separates the two cases at the time of entry.
- Since 1990 there are only three prolonged bears (2000–02, 2007–09, 2022), each with a different macro signature. Almost every rule that "works" in 2013–2026 works because of the single 2021–23 episode.
- The least bad candidate is waiting until VIX is clearly below its recent peak. It lowers the share of large losses, but does not raise average index returns.
- Spreading entries over time is better supported than predicting the regime.

## 1. Returns after VIX spikes versus persistently elevated VIX

### Takeaway
VIX level alone has weak forecasting power in the literature. The variance risk premium and the shape of the term structure do better, mostly in-sample and at about 3 months. VIX in backwardation (spot above 3-month) marks acute panic and is followed by *better* returns, while a high VIX in contango was the 2021–22 pattern. That last contrast rests on one episode and reverses in 1990–2012 data.

### Cited Findings

**VIX level**
- In 1996–2010 daily data, the one-month VIX alone explains 0.00% (1 month), 0.06% (3 months), 1.94% (6 months) and 3.68% (12 months) of S&P 500 returns (adj. R²). Only the 12-month result is significant. IS. [FT] — [Johnson 2011 working paper](https://www.bauer.uh.edu/departments/finance/documents/seminars/Johnson_020712.pdf)
- Squared VIX "itself fails to predict stock returns" at 1, 3 and 12 months (adj. R² about 0). IS, data to 2010. [FT] — [Bekaert and Hoerova 2014](https://business.columbia.edu/sites/default/files-efs/citation_file_upload/The%20VIX%2C%20the%20variance%20premium%20and%20stock%20market%20volatility.pdf)

**Term structure**
- Adding the full VIX term structure raises adj. R² to 1.99%, 5.22%, 8.54% and 7.41% at 1, 3, 6 and 12 months. The 1-month result is not significant. Most of the power comes from the *fourth* principal component, which carries 0.08% of the variance. The ordinary slope (PC2) has a p-value of 4.7% at 3 months and R² of 1.7%. IS. [FT] — [Johnson 2011](https://www.bauer.uh.edu/departments/finance/documents/seminars/Johnson_020712.pdf)
- VIX futures 2010–2017: a negative slope (backwardation) is followed by higher S&P 500 returns (significant at 1 day, 1 week, 1 quarter; not at 1 month). Contango has no significant relation. Adj. R² is only 0.9–3.5%, everything is IS, and the sample contains no prolonged bear market. [PAGE] — [Fassas and Hourvouliades 2019](https://mdpi.com/1911-8074/12/3/113)

**Variance risk premium (VRP, implied minus realised variance)**
- With the simple measure (VIX² minus past month's realised variance), quarterly adj. R² is 13% including the 2008 crisis, against 7% in the original pre-2008 sample. With better volatility models it falls to 2.5–4.2%. The authors say the original results exaggerate the predictive power, but the VRP remains a reliable predictor. Return regressions are IS. [FT] — [Bekaert and Hoerova 2014](https://business.columbia.edu/sites/default/files-efs/citation_file_upload/The%20VIX%2C%20the%20variance%20premium%20and%20stock%20market%20volatility.pdf)
- Conditional variance (the "real" volatility part) gets a *negative* coefficient next to the VRP (−0.33 at 3 months, p<1%, in the preferred model), and predicts economic weakness and financial instability better than the VRP does. [FT] — [Bekaert and Hoerova 2014](https://business.columbia.edu/sites/default/files-efs/citation_file_upload/The%20VIX%2C%20the%20variance%20premium%20and%20stock%20market%20volatility.pdf)
- OOS evidence is mixed: one study reports OOS success and cites Pyun (2016) for weak OOS performance. [ABS] — [working draft, University of Reading](https://centaur.reading.ac.uk/81483/1/Draft_OIV.pdf)

**Spike versus persistence**
- Investors' volatility expectations adjust slowly: they first under-react to a volatility shock and later over-react. This implies a weak or even negative risk-return relation right after the shock and better returns later. [ABS] — [Lochstoer and Muir 2022, J. Finance](https://econpapers.repec.org/RePEc:bla:jfinan:v:77:y:2022:i:2:p:1055-1096)
- Moreira and Muir recommend cutting exposure when volatility jumps and rebuilding gradually as the shock fades, because volatility is less persistent than expected returns. [ABS] — [NBER w22208](https://www.nber.org/papers/w22208)
- **Counter-evidence:** across 103 equity strategies, volatility-managed portfolios do not systematically beat unmanaged ones, and realistic real-time versions have *lower* Sharpe ratios. [ABS] — [Cederburg, O'Doherty, Wang, Yan 2020, JFE](https://econpapers.repec.org/RePEc:eee:jfinec:v:138:y:2020:i:1:p:95-117)

**[OWN] Signal days (VIX ≥ 24.5) since 1990, forward 126-day return** — data: [Yahoo ^VIX](https://finance.yahoo.com/quote/%5EVIX/), [Yahoo ^IXIC](https://finance.yahoo.com/quote/%5EIXIC/)
- Nasdaq Composite averages +14.4% after signal days against +7.0% on all days. The share of outcomes below −10% is about the same (12.2% vs 11.3%). The signal raises the mean but does not shrink the bad tail.
- Bad outcomes cluster by year: share of signal days followed by a Nasdaq fall of more than 10% was 79% (2000), 51% (2001), 29% (2007), 23% (2008), 27% (2021), 20% (2022), 4% (2002) and 0% in every other year.

| Condition on a signal day [OWN] | 1990–2012: Nasdaq 126d mean, on / off | 1990–2012: share below −10%, on / off | 2013–2026: large-loss rate of the system's stocks, on / off |
|---|---|---|---|
| VIX ≥ 30 | +20.3% / +9.3% | 4% / 21% | 4.2% / 6.9% |
| VIX ≥ 35 | +22.2% / +11.9% | 3% / 16% | 1.7% / 6.6% |
| VIX ≥ 40 | +25.4% / +12.5% | 3% / 15% | 1.3% / 6.4% |
| VIX3M < VIX (backwardation; from 2006) | +8.5% / +17.2% | 16% / 0% | 4.0% / 6.9% |
| 63-day median VIX ≥ 22 (persistent) | +16.6% / +2.5% | 12% / 19% | 6.1% / 5.6% |
| VIX below 21-day realised volatility | +7.6% / +16.0% | 20% / 12% | 4.6% / 6.4% |

("Large loss" = did not reach +10% in 126 trading days and fell more than 30%; volatility ≥ 80%, weak fundamentals excluded; average over days.)

### Inferences
- **Higher VIX is safer for this system, consistently in both halves.** The dangerous zone is a *moderately* high VIX (24.5–30) that never reaches panic levels. This agrees with the project's earlier finding and is the most stable relation in the table.
- Persistence of high VIX is not a danger sign in itself: in 1990–2012 persistent episodes did better than fresh ones.
- Backwardation as "good panic" flips sign between halves (2008 was backwardated and bad). Do not use it as a filter on its own.

### Gaps
- No study found that tests the VIX/VIX3M ratio as a stand-alone, truly OOS filter for S&P 500 returns.
- VVIX: no usable evidence found for separating regimes. Yahoo history starts only in January 2007.
- The published JFQA version of Johnson's paper and Lochstoer–Muir's return-by-horizon numbers were not read.

## 2. Monetary tightening, yield curve, credit spreads, financial conditions

### Takeaway
Credit spreads forecast bear markets 1–3 months ahead and the term spread 12+ months ahead, with genuine OOS tests to 2011. But these are statistical improvements, not clean switches. Rising short rates fit 2000 and 2022 and miss 2007–09. They also gave false alarms in late 1997, 1999 and 2018, and they had not yet moved enough in November 2021–January 2022, when the loss cluster began.

### Cited Findings

**Bear-market forecasting**
- Monthly US data, OOS period 1965–2011, recursive estimation: the default yield spread (Baa−Aaa) has significant OOS power under 6 months and is best at 1 and 3 months. Inflation works at 1, 6 and 12 months; the term spread at 12 months and longer. **Stock variance predicts bears in-sample but has no OOS power at any horizon.** [FT] — [Chen, Chen, Chou 2013](https://mpra.ub.uni-muenchen.de/49093/1/MPRA_paper_49093.pdf)
- The superiority of the default spread at 1–3 months is significant only at the 10% level. At 12–24 months the differences between predictors are not significant. Bears are defined by a Markov-switching model's filtered probabilities, not by the −20% rule. [FT] — [Chen, Chen, Chou 2013](https://mpra.ub.uni-muenchen.de/49093/1/MPRA_paper_49093.pdf)
- Moving to T-bills when the 1-month-ahead bear probability exceeds 30% beat buy-and-hold ($15.65 per $1 invested, price index) for most predictors, 1965–2011. The default spread, inflation and stock variance gave the best results. I saw no mention of transaction costs in the parts I read. [FT] — [Chen, Chen, Chou 2013](https://mpra.ub.uni-muenchen.de/49093/1/MPRA_paper_49093.pdf)
- Earlier paper: the term spread and inflation are the most useful macro predictors, both IS and OOS, and bear markets are easier to predict than returns. [ABS] — [Chen 2009, JBF](https://econpapers.repec.org/RePEc:eee:jbfina:v:33:y:2009:i:2:p:211-223)

**Excess bond premium (EBP) and curve (target = recession, not stock returns)**
- A 50 bp rise in the EBP raises the 12-month recession probability by about 15 points (1973–March 2016, IS, pseudo-R² 0.288 for EBP alone). Documented false positive: 2002. The implied probability also hit about 55% in February 2016, and no recession followed. [PAGE] — [FEDS Note, April 2016](https://www.federalreserve.gov/econresdata/notes/feds-notes/2016/recession-risk-and-the-excess-bond-premium-20160408.html)
- OOS AUROC 1978–2018 for recession within 12 months: term spread 0.70, EBP 0.78, both 0.88. For the *transition into* recession: term spread 0.93 and **EBP only 0.59**. The EBP mostly recognises trouble already under way. [PAGE] — [FEDS Note, December 2019](https://www.federalreserve.gov/econres/notes/feds-notes/out-of-sample-performance-of-recession-probability-models-20191213.htm)
- The near-term forward spread beats the 10y−2y spread for recessions (1972–2018). The note does not test stock returns. [PAGE] — [FEDS Note, June 2018](https://federalreserve.gov/econres/notes/feds-notes/dont-fear-the-yield-curve-20180628.html)

**Policy stance**
- US stock returns are higher and less volatile when the Fed is easing (38 years of data). [ABS] — [Conover, Jensen, Johnson, Mercer 2005, FAJ](https://rpc.cfainstitute.org/en/research/financial-analysts-journal/2005/is-fed-policy-still-relevant-for-investors)
- Bears with a recession averaged −36% and 27 months to the trough, without one −18% and 10 months. Useful only if the recession were known in real time. [ABS] — [LPL Research](https://qa65.lpl.com/research/blog/s-p-500-teetering-on-the-edge-of-a-bear-market.html)

**[OWN] State at the first signal day of selected episodes** (3-month bill change over 6 months; 10y−3m curve) — data: [Yahoo ^IRX](https://finance.yahoo.com/quote/%5EIRX/), [Yahoo ^TNX](https://finance.yahoo.com/quote/%5ETNX/)

| First signal day | Bill, 6m change | Curve | S&P 500 vs 200d avg | Nasdaq +126d, episode average |
|---|---|---|---|---|
| 1997-08-13 (runs to 2000-05) | +0.16 | +1.17 | +13.9% | +24.9% |
| **2000-10-10** | **+0.37** | −0.25 | −4.1% | **−13.0%** |
| 2002-06-13 | +0.08 | +3.22 | −8.9% | +15.6% |
| **2007-08-03** | **−0.30** | 0.00 | −1.2% | **−3.5%** |
| **2008-07-02** (runs to 2010-08) | **−1.38** | +2.17 | −10.6% | +16.5% (first day −30.0%) |
| 2011-07-29 | −0.05 | +2.72 | +0.6% | +15.6% |
| 2015-08-21 | +0.01 | +2.03 | −5.1% | +0.1% |
| 2018-02-05 | **+0.41** | +1.34 | +4.5% | +13.0% |
| 2018-10-11 | **+0.50** | +0.92 | −1.4% | +20.4% |
| 2020-02-24 | −0.44 | −0.13 | +6.0% | +27.2% |
| **2021-09-20** (runs to 2023-03) | **+0.02** | +1.28 | +6.1% | **−2.0%** |
| 2024-12-18 (incl. April 2025) | −0.99 | +0.26 | +6.4% | +34.5% |
| 2026-03-06 | −0.43 | +0.56 | +2.4% | +22.4% |

**[OWN] As filters on signal days** — data as above plus [FRED BAA10Y](https://fred.stlouisfed.org/series/BAA10Y) and [FRED NFCI](https://fred.stlouisfed.org/series/NFCI)

| Rule | 1990–2012: share of Nasdaq outcomes below −10%, on / off | 2013–2026: large-loss rate, on / off | 2013–2026 without the 2021–23 episode, on / off |
|---|---|---|---|
| 3m bill up ≥ 0.25 pp in 6 months | 49% / 10% (3 episodes) | 10.1% / 3.5% (3 episodes) | **1.5% / 2.5%** |
| 10y up ≥ 0.5 pp in 6 months | **3% / 15%** (wrong sign) | 11.1% / 3.0% | 5.8% / 2.2% |
| Curve 10y−3m < 0 | 98% / 10% (1 episode) | 12.1% / 5.6% (19 days) | not computed |
| Baa−10y up ≥ 0.25 pp in 3 months | 15% / 13% | **4.2% / 7.0%** (wrong sign) | not computed |
| NFCI > 0 (revised data, not real time) | 9% / 16% (wrong sign) | 0.7% / 6.4% (1 episode) | not computed |

- The bill rule flagged 81% of signal days from November 2021 to June 2022, but monthly averages of the 6-month change were only +0.03 (Nov 2021), +0.03 (Dec 2021) and +0.13 pp (Jan 2022). **It flagged no signal day before February 2022, so it missed the start of the loss cluster.** [OWN]
- Bill rule by date: correct in 2000 (from February), one day in September 2008, and February–August 2022. False alarms in November–December 1997, April–October 1999 (the Nasdaq then rose 13–74% in 126 days), 2018, and again from September 2022, when it stayed on through the recovery. [OWN]

**Data availability (free)**
- **High-yield spread on FRED is no longer usable for history:** since April 2026 the ICE BofA series carries only 3 years of observations. [PAGE] — [FRED BAMLH0A0HYM2](https://fred.stlouisfed.org/series/BAMLH0A0HYM2)
- Baa minus 10-year Treasury: daily, from 1986-01-02 (first date from the downloaded series). — [FRED BAA10Y](https://fred.stlouisfed.org/series/BAA10Y)
- NFCI: weekly, from January 1971, history is revised. — [FRED NFCI](https://fred.stlouisfed.org/series/NFCI)
- EBP: monthly from January 1973, published around the fourth business day, **whole history can be revised**, free CSV. [PAGE] — [FEDS Note, October 2016](https://www.federalreserve.gov/econres/notes/feds-notes/updating-the-recession-risk-and-the-excess-bond-premium-20161006.html)

### Inferences
- Tightening separates 2000 and 2022 from 1998, 2010, 2011, 2020 and 2025, but not from 1997, 1999 or 2018, and it fails on 2007–09, when the Fed was already cutting. Two of three bears caught, each late or partly, against three false-alarm periods is not enough for an on/off switch.
- Once credit spreads widen during a VIX signal, much of the panic is already priced. They may help to forecast the bear *before* it starts, which is a different question from ours.
- A tightening flag could justify smaller positions, not a full stop.

### Gaps
- No peer-reviewed test found of "short rates rising" conditional on a VIX spike.
- No false-alarm rate per episode is published for the Chen-type models.
- A real-time (vintage) test of NFCI or EBP was not done.

## 3. Trend and breadth

### Takeaway
Trend filters protect in long declines but exit and re-enter late in V-shaped ones, and their return advantage is weak after the 1930s–40s. On VIX-signal days "below the 200-day average" does not separate good from bad. The trend of the *system's own universe* (high-volatility stocks) would have warned in November 2021 when the S&P 500 did not, but that is one episode, found after the fact.

### Cited Findings

**200-day average and trend**
- US data 1860–2014, 0.25% one-way cost: moving-average rules beat buy-and-hold on Sharpe ratio over the full period, but support comes mainly from 1860–1942. The summary reports no statistical outperformance after 1932. [PAGE, partly paywalled] — [CXO Advisory on Zakamulin](https://www.cxoadvisory.com/technical-trading/long-run-moving-average-horse-race-for-timing-the-u-s-stock-market)
- With realistic costs and OOS testing, reported market-timing performance is "highly overstated". [ABS] — [Zakamulin 2014, J. Asset Management](https://link.springer.com/article/10.1057/jam.2014.25)
- Four S&P 500 drawdowns deeper than 20% since 2000: a trend-following fund index returned +51.4% (2000–02), +31.7% (2007–09), +33.9% (2022), but −2.4% in February–March 2020. The average dip-buying rule lost 14.7%, 34.0%, 7.7% and 17.3%. Trend works in prolonged declines, not in short sharp ones. This index is long/short and multi-asset, so a long-only investor cannot copy it. [FT] — [AQR, Hold the Dip, 2025](https://www.aqr.com/-/media/AQR/Documents/Alternative-Thinking/AQR-Alternative-Thinking---Hold-the-Dip.pdf?sc_lang=en) (AQR sells trend-following funds: conflict of interest)

**Breadth**
- Zweig breadth thrust (10-day average of NYSE advances / (advances + declines) rising from below 40% to above 61.5% within 10 days): about 20 events since the 1950s, advertised as always positive after 6 and 12 months. [PAGE, promotional] — [AOL/Motley Fool](https://www.aol.com/articles/rare-perfect-market-indicator-just-152629134.html)
- Event counts differ between sources (18, 19 or 20), and falls of 20–30% within a year after a signal are mentioned. No peer-reviewed test found. [ABS] — [Motley Fool, April 2025](https://www.fool.com/investing/2025/04/27/rare-wall-street-event-19th-time-80-years-perfect)
- Breadth ratios and index-over-moving-average indicators (20, 50, 200 days) were tested in a recent paper; the conclusion is cautious ("some" strategies may be effective). Effect sizes not seen. [ABS] — [Yu, Webb, Lin 2025, J. of Investing](https://www.ebsco.com/articles/business-and-management/0252f6b4-ed01-5be8-8544-9c13b6170788/the-use-of-index-specific-market-breadth-and-index-over-moving-average-indicators-in-stock-trading-strategies)

**[OWN] Danger rules on signal days, 2013–2026** (430 days, 13 episodes; base large-loss rate 5.9%) — data: project files, [Yahoo ^GSPC](https://finance.yahoo.com/quote/%5EGSPC/)

| Danger rule | Large-loss rate, on / off | Same, without the 2021–23 episode | Share of Nov 2021–Jun 2022 days flagged | False-alarm share of days in other episodes |
|---|---|---|---|---|
| S&P 500 below 200d | 6.4% / 4.9% | 1.4% / 3.6% | 89% | 50% |
| 200d slope negative (21 days) | 5.1% / 6.6% | 1.2% / 3.0% | 43% | 31% |
| Russell 2000 (IWM) below 200d | 6.8% / 3.2% | 2.0% / 3.2% | 100% | 60% |
| < 40% of NASDAQ stocks above own 200d | 7.1% / 2.7% | 2.3% / 2.7% | 100% | 57% |
| New 252-day lows > 5% of stocks (10-day avg) | 7.8% / 3.3% | 2.6% / 2.4% | 94% | 39% |
| **Equal-weight index of high-volatility stocks below its 200d** | **9.2% / 2.7%** | **1.7% / 2.7%** | **100%** | **22%** |

- In November 2021 the S&P 500 was 6.7% *above* its 200-day average, while the high-volatility index was 8.6% *below* its own and 23.5% off its high. At the first signal day of the 12 other episodes that index was above its average in 10. [OWN]
- 1990–2012 check of the classic filters: S&P 500 below 200d gave +12.9% / +17.4% (Nasdaq 126d mean, on / off) with 16% / 7% of outcomes below −10%. Nasdaq below 200d: +12.4% / +17.5%, 16% / 8%. Right direction, but signal days below the average were still very profitable on average. [OWN]
- "S&P 500's 252-day high more than 60 days ago": 16% / 8% below −10% in 1990–2012, but 5% / 10% in 2013–2026. The sign reverses. [OWN]

### Inferences
- A 200-day filter would remove the good days of 2020 and 2025 along with the bad days of 2022. This matches the project's earlier decision to drop it as a *buy* signal, and argues equally against using it as a *veto*.
- The high-volatility index is the most interesting new candidate because it measures the system's own risk. Outside 2021–23 it has no predictive value at all, so it rests on n = 1. It is also computed from stocks still listed today.

### Gaps
- No OOS study found on percentage of stocks above their averages.
- Breadth for 1990–2010 could not be checked: local prices start in June 2011 and contain only survivors.

## 4. Momentum crashes, market states, reversal and volatile stocks by regime

### Takeaway
The "panic state" literature says high volatility *after a long decline* is when beaten-down, volatile stocks rebound most violently. For a long-only buyer this is the favourable state. The dangerous state is the opposite: high volatility early, after a strong two- or three-year run, when speculative stocks are still expensive. These indicators would not have flagged November 2021.

### Cited Findings
- Bear indicator = past 24-month market return negative; panic = bear indicator × variance of daily returns over the past 126 days. 14 of the 15 worst momentum months (1927–March 2013) followed a negative two-year market return, and all 15 came in months when the market rose. [FT] — [Daniel and Moskowitz, Momentum Crashes](https://business.columbia.edu/sites/default/files-efs/pubfiles/4607/mom11.pdf)
- The crash comes from losers rising: March–May 2009 market +26%, loser decile +163%; July–August 1932 market +82%, losers +232%. [FT] — [Daniel and Moskowitz](https://business.columbia.edu/sites/default/files-efs/pubfiles/4607/mom11.pdf)
- Market states (sign of the past 36-month return): six-month momentum earns 0.93% a month after UP and −0.37% (not significant) after DOWN markets, 1929–1995. Robust to 12- and 24-month definitions. [ABS] — [Cooper, Gutierrez, Hameed 2004](https://typeset.io/pdf/market-states-and-momentum-4wtc7g4rqv.pdf)
- Returns from short-term reversal (a proxy for providing liquidity) are highly predictable with VIX, and expected returns and Sharpe ratios rise strongly with it, in data centred on 1998–2010. [ABS] — [Nagel 2012](https://www.nber.org/papers/w17653)
- When sentiment is high at the start of a period, young, small, volatile, unprofitable, extreme-growth and distressed stocks earn relatively *low* subsequent returns; when it is low, relatively high ones (1963–2001). [ABS] — [Baker and Wurgler 2006](https://nber.org/papers/w10449)
- More than 100 markets over four centuries: after a fall above 50% in 12 months markets tend to rebound the next year, while **smaller declines tend to persist**. [ABS] — [Goetzmann and Kim 2018](https://nber.org/papers/w23830)
- 196 dip-buying rules on the S&P 500, 1965–September 2025: Sharpe ratio on average 0.04 below buy-and-hold (−16%), over 60% of rules worse; since October 1989 it is 0.27 worse (−47%). Only 16 of 196 alphas (8%) are significant, before costs. Reason given: dip buying bets on reversal at a horizon where momentum dominates. [FT] — [AQR 2025](https://www.aqr.com/-/media/AQR/Documents/Alternative-Thinking/AQR-Alternative-Thinking---Hold-the-Dip.pdf?sc_lang=en)
- [OWN] S&P 500 24-month return negative on a signal day: 1990–2012 Nasdaq 126d mean +12.7% against +15.6% when positive. In 2013–2026 it occurred on only 21 days in 2 episodes (large-loss rate 1.4%). Before the first 2021 signal the 24-month return was +44.9%. — data: [Yahoo ^GSPC](https://finance.yahoo.com/quote/%5EGSPC/)

### Inferences
- Consistent story for this system: volatile losers pay off *late* in a decline (VIX very high, long fall behind) and hurt *early* (VIX 25–30, index near its high, speculative stocks rolling over after a boom). Literature and own data agree on direction, but the timing of "late" is only known afterwards.
- AQR's result concerns the index without a VIX condition, so it does not refute the VIX ≥ 24.5 signal. It is a warning about the base rate for dip rules.

### Gaps
- Full texts of Nagel, Cooper et al. and Baker–Wurgler could not be opened (access refused or redirected); their exact coefficients are not reported here.
- No study found that tracks unprofitable small-cap growth specifically by Fed regime with OOS testing.

## 5. Is the common component of individual crashes predictable?

### Takeaway
Crash risk and idiosyncratic volatility do share a common, persistent component, so "when" being more important than "which" fits the literature. But high tail risk predicts *higher* average market returns over the next year. It is a risk premium, not an exit signal.

### Cited Findings
- Tail risk estimated each month from the cross-section of individual price crashes: one standard deviation higher means about 4.5% higher market excess return over the next year. Stocks with high tail-risk loadings earn 5.4% more a year. [ABS] — [Kelly and Jiang 2014](https://econpapers.repec.org/RePEc:nbr:nberwo:19375)
- For the annual horizon, reported R² is 6.1% IS and 4.5% OOS, better than the usual predictors. The monthly tail series is highly persistent. [ABS, snippet] — [Kelly and Jiang, NBER w19375](https://www.nber.org/papers/w19375.pdf)
- Firms' idiosyncratic volatilities share a strong common factor (CIV) whose shocks are priced: the lowest CIV-beta quintile earns 5.4% a year more than the highest. No claim found that CIV forecasts crashes. [ABS] — [Herskovic, Kelly, Lustig, Van Nieuwerburgh 2016](https://www.nber.org/papers/w20076)
- [OWN] On signal days in 2013–2026 the large-loss rate averaged 12.3% inside the September 2021–March 2023 episode and 2.5% elsewhere. Net result per trade: +0.45% against +6.9%. Worst months: November 2021 32%, February 2022 28%, April 2022 27%, December 2021 22%. — data: project `crash_panel.parquet`

### Inferences
- The entry-month AUC of about 0.70 is a hindsight ceiling. Nothing found suggests that a real-time timing model would come close to it.
- Even inside the bad episode, months varied from 4% to 32%. Entries from July 2022 on were mostly acceptable.

### Gaps
- No study forecasts the *share* of individual stocks that will crash over the next 6 months.
- The Kelly–Jiang measure was not computed on the project's data. It needs a full cross-section including delisted stocks.

## 6. Number of independent episodes and overfitting

### Takeaway
There are about 12–24 VIX ≥ 24.5 episodes since 1990 depending on the definition, but only 3 prolonged bears and, in the stock-level data, exactly one. No statistical method can validate a regime switch on that. Prefer rules with a prior economic reason, few parameters and graceful failure.

### Cited Findings

**[OWN] Episode count** — data: [Yahoo ^VIX](https://finance.yahoo.com/quote/%5EVIX/)
- 1,754 signal days out of 9,307 trading days since 1990 (19%).
- Number of episodes by minimum quiet gap between them: 50 (21 trading days), **24 (63 days)**, 12 (126 days).
- Of the 23 completed episodes (63-day gap), average forward Nasdaq return was negative in 4 and below −10% in only **1** (October 2000–February 2002).
- The stock-level panel (2013–2026) covers 13 episodes, of which only 2021–23 was bad.

**Methodology literature**
- 29 newer predictors from 26 papers re-tested with data to 2021: more than a third are no longer significant even in-sample, and of the rest half perform poorly OOS. Only a few survive. [ABS] — [Goyal, Welch, Zafirov 2024, RFS](https://econpapers.repec.org/RePEc:oup:rfinst:v:37:y:2024:i:11:p:3490-3557.)
- With the number of factors already tried, a new one should have a t-statistic above about 3.0 instead of 2.0; most claimed findings are probably false. [ABS] — [Harvey, Liu, Zhu 2016, RFS](https://nber.org/papers/w20592)
- AQR makes the same point about its own 196 rules: ±1.96 is too low a bar. [FT] — [AQR 2025](https://www.aqr.com/-/media/AQR/Documents/Alternative-Thinking/AQR-Alternative-Thinking---Hold-the-Dip.pdf?sc_lang=en)

**[OWN] What happens when episodes, not days, are resampled** (net result per trade, rule on minus rule off, 2013–2026, 95% range)

| Danger rule | Difference | 95% range |
|---|---|---|
| 3m bill +0.25 pp in 6 months | −4.1 pp | [−5.4; +3.0] |
| 10y +0.5 pp in 6 months | −5.2 pp | [−5.7; +0.5] |
| High-volatility index below 200d | −4.0 pp | [−5.7; +3.2] |
| S&P 500 below 200d | −1.1 pp | [−2.0; +8.7] |
| VIX3M ≥ VIX | −2.0 pp | [−5.1; +1.8] |
| VIX < 30 | −1.6 pp | [−2.6; −0.3] |
| VIX less than 15% below its 21-day peak | −2.8 pp | [−3.6; −0.5] |

Only the last two exclude zero. 13 rules were bootstrapped (7 shown; the other 6 include zero), but about 45 rule variants were looked at in total, so these two ranges are too optimistic. With 13 episodes the bootstrap itself is also unreliable.

**Method and limits of the own calculations**
- Indicators use closing data known on the signal day (BAA10Y lagged one day, NFCI five days, but in revised form). Thresholds are round numbers, and most rules were listed before looking at results. The high-volatility index, the breadth rules and the threshold sweep were added afterwards.
- Stock results use only companies still listed today, so true loss rates are higher. Figures are averages over days, so they differ slightly from the project's pooled figures.
- Overlapping 126-day windows make day counts look far more informative than they are.

### Inferences
- The 2021–23 episode cannot be used both to find a rule and to prove it. Almost every macro or trend rule here loses its effect when that episode is left out. The exception, the 10-year yield rule (5.8% vs 2.2%), then rests on 20 days in 3 episodes and had the wrong sign in 1990–2012.
- The honest test is prospective: fix one rule now and judge it over future episodes. Since 1990 that is fewer than one episode a year, and a prolonged bear about once a decade.

### Gaps
- No methodological paper found that deals specifically with regime rules based on fewer than 5 bear markets.

## 7. Staggering and confirmation rules

### Takeaway
Waiting for VIX to fall at least 15% below its 21-day peak roughly halved the large-loss rate in 2013–2026, inside and outside the bad episode in the same direction. But it skips half of the signal days and did not improve mean index returns. Staggering does not raise returns; it cuts the damage of hitting the wrong month, which is the actual problem here.

### Cited Findings

**Waiting for VIX to fall**
- [OWN] Signal days split by distance of VIX from its 21-day peak — data: [Yahoo ^VIX](https://finance.yahoo.com/quote/%5EVIX/), project files:

| VIX at least … below its 21-day peak | 2013–26 large-loss rate, yes / no | Inside 2021–23 | Other episodes | 1990–2012 Nasdaq 126d mean, yes / no | 1990–2012 share below −10% |
|---|---|---|---|---|---|
| 5% | 4.8% / 8.5% | 11.7 / 13.3 | 1.6 / 4.9 | +15.0% / +11.8% | 12% / 18% |
| 10% | 4.4% / 8.2% | 11.2 / 13.3 | 1.5 / 4.3 | +14.7% / +13.4% | 11% / 17% |
| **15%** | **3.6% / 8.1%** | 10.0 / 13.4 | 1.5 / 3.8 | +14.0% / +14.3% | 10% / 16% |
| 20% | 3.2% / 7.7% | 11.5 / 12.4 | 1.3 / 3.6 | +14.3% / +14.1% | 8% / 15% |
| 25% | 2.5% / 7.0% | 13.6 / 12.2 | 1.4 / 3.0 | +15.3% / +14.0% | 4% / 15% |

- Net result per trade with the 15% rule: +6.1% against +3.3% on the other days; inside 2021–23 +1.8% against −0.3%. It keeps 209 of 430 days and 8 of 13 episodes, so short one- to three-day spikes are often missed entirely. [OWN]
- **Negative result:** comparing within episodes, waiting gave a better 126-day Nasdaq return in only 2 of 7 (1990–2012) and 3 of 8 (2013–2026) episodes. The benefit is in the tail, not in the average. [OWN]
- VIX closing below 20 after at least 30 sessions above it: results improved when the S&P 500 was at least 1% above its 200-day average, but signals failed early in the 2001–02, 2008 and 2022 bears. Number of signals not stated. [PAGE] — [SentimenTrader, May 2025](https://sentimentrader.com/blog/calm-conditions-make-a-comeback)
- A commercial "VIX plunge" study had only seven signals, the first followed by a further fall of up to 9.8%. [ABS] — [Benzinga](https://www.benzinga.com/markets/equities/26/12/63799744/format=auto)

**Price confirmation** [OWN, 2013–2026, SPY] — data: [Yahoo SPY](https://finance.yahoo.com/quote/SPY/)

| Entry rule on signal days | Days / episodes | Large-loss rate | Net per trade | Net inside 2021–23 |
|---|---|---|---|---|
| Every signal day | 430 / 13 | 5.9% | +4.7% | +0.5% |
| First signal day of the episode | 13 / 13 | 13.3% | +0.5% | −0.8% |
| First signal day of each month | 52 / 13 | 10.1% | +2.0% | −3.9% |
| VIX ≥ 15% below 21-day peak | 209 / 8 | 3.6% | +6.1% | +1.8% |
| SPY at a new 10-day high | 48 / **4** | 2.7% | +6.4% | +1.7% |
| SPY above its 50-day average | 132 / **4** | 3.6% | +6.0% | **−3.7%** |

- "SPY above the 50-day average" made things worse in the bear market, because it buys bear-market rallies. The 10-day-high rule covers only 4 episodes. [OWN]
- The first signal day is the worst entry. One single-day episode (2019-08-05) with very few qualifying stocks strongly affects the 13.3% figure. [OWN]

**Tranches**
- Lump sum beats three-month cost averaging 68% of the time after one year (1976–2022, global equities), but cost averaging wins in the worst outcomes (below the 25th percentile). [FT] — [Vanguard 2023](https://corporate.vanguard.com/content/dam/corp/research/pdf/cost_averaging_invest_now_or_temporarily_hold_your_cash.pdf)
- The project's own measurement: 10 stocks bought on one day had a worst-5% outcome of −15%, 10 stocks over 5 different months −10%, 20 stocks over 10 months −6%, with a similar average. — project file `irodalomkutatas.md`, section 4c

### Inferences
Practical rules, ordered by strength of support. The exact numbers are suggestions, not estimated optima.
1. **Cap the capital committed per calendar month and per episode** (for example, at most one fifth of the intended total a month). Needs no forecast and directly limits a November 2021-type cluster. Cost: less invested in short V-shaped panics.
2. **Do not spend the allocation on the first signal day. Prefer days when VIX is at least 10–15% below its 21-day high but still ≥ 24.5.** The effect is stable between 5% and 20%, which speaks against a lucky threshold, and it has an economic reason (volatility shocks are under-reacted to at first). It is still unproven.
3. **Scale up with VIX level:** larger tranches at VIX ≥ 30–35, smaller ones at 24.5–30. Same direction in both halves.
4. **Warning light, not a switch:** halve the tranche when the 3-month bill is up ≥ 0.25 pp in 6 months *and* the high-volatility stock index is below its 200-day average. The combination itself was not tested. The parts have one or two true alarms each, and the bill rule has three false-alarm periods (1997, 1999, 2018).
5. **Do not use as a veto:** S&P 500 below its 200-day average, its slope, backwardation, NFCI, or Baa spread widening.

**Current state, 2026-12-15** [OWN] — data: [Yahoo ^VIX](https://finance.yahoo.com/quote/%5EVIX/), [Yahoo ^IRX](https://finance.yahoo.com/quote/%5EIRX/)
- The signal is on (episode began 2026-11-05, peak close 35.9, now 25.25, i.e. 30% below the 21-day peak).
- The S&P 500 is 5.8% below its 200-day average, whose slope is still positive. VIX3M/VIX is 1.02.
- The 3-month bill is **up 0.64 pp in 6 months**, so the tightening warning is on. A rise of at least 0.25 pp on signal days occurred in 2000 and 2022 (bad), but also in 1997, 1999 and 2018 (harmless). This is a description, not a forecast.

### Gaps
- No peer-reviewed OOS study found on "wait for VIX to fall from its peak" or on breadth thrusts as entry filters.
- Not simulated: a full portfolio with limited capital, where skipped days mean idle cash. The per-trade figures above ignore that cost.
- Not tested: combined rules. Deliberately so, because with one bad episode any combination can be made to fit.
