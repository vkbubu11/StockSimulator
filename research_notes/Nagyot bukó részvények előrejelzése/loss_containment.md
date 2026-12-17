# Loss containment for a many-small-wins / rare-large-losses strategy

Compiled 2026-12-15. Research on methods, not personal investment advice.

**Evidence labels.** [FT] = I read the relevant sections and tables in the full text (not every page). [AB] = abstract or publisher summary only. [SN] = search snippet or secondary summary only; check before quoting. [OWN-DATA] = already measured in this project (assignment brief or `irodalomkutatas.md`). [TOY] = my own simulation or arithmetic for these notes; not evidence about real stocks.

**[TOY] specification (to reproduce).** 200,000 paths of one stock, 80% annual volatility, daily steps, limit fills through a Brownian-bridge intraday maximum, stops on closes, zero interest, no costs. Annual drift set to +30%, 0 or −30%. A fat-tailed check (Student-t, 4 d.f.) gave the same picture.

## 1. Take-profit and exits: does the +10% cap itself create the bad payoff shape?

### Takeaway
Yes, mostly. Selling rebounds at a fixed +10% mechanically produces about 82–87% winners and a few very large losers even in a random walk with no edge, and the one direct long-sample test I found shows that a +10% exit on past losers removes the return while leaving the worst month unchanged. A wider or partly open target is therefore the best-supported change to test, but it raises the mean and the right tail; it does not shrink the left tail.

### Cited Findings

**Direct evidence on a +10% exit (the most relevant table found)**
- Han, Zhou and Zhu (working paper, Oct 2014; US stocks 1926–2013, monthly, equal-weighted, gross of costs) stop the *short* loser leg when a stock rises 10% above its last month-end price and then hold T-bills to month-end. Read from the long side, this is a +10% take-profit on past losers. Loser decile, average excess return per month: **+0.24% (t = 0.89) without the exit, −0.42% (t = −2.28) with it**. Skewness goes from **+1.17 to −1.35**; best month from +66.10% to +12.81%; **worst month stays at about −39% (−39.50% vs −39.27%)** [FT] — [Han, Zhou, Zhu](https://forum.valuepickr.com/uploads/short-url/pZjwmAYhGmHwiZhz9LPbZW5yR6r.pdf)
- The same table shows a dose response: exit at +5% gives −0.83% per month (skew −1.97), at +15% gives −0.15% (skew −0.95) [FT] — [same](https://forum.valuepickr.com/uploads/short-url/pZjwmAYhGmHwiZhz9LPbZW5yR6r.pdf)
- Caveats: the loser decile is defined by 6-month past return, not by panic days or by 80% volatility; the trigger resets monthly; open prices are missing for 1962–1992, which the authors say overstates their results for that period [FT] — [same](https://forum.valuepickr.com/uploads/short-url/pZjwmAYhGmHwiZhz9LPbZW5yR6r.pdf)

**Exit style determines skewness**
- Ebert and Hilpert (2015 working paper; 7,700 technical rules on a 300-stock stratified CRSP sample, 1962–2013): trend-chasing exits, which behave like a trailing stop, have median trade skewness 0.62 against 0.28 for random-timing trades. They state that contrarian rules reverse this and skew trading profits to the left, and compare it to penny-picking in front of a steamroller [FT] — [Ebert, Hilpert](https://www.unsw.edu.au/business/sites/default/files/seminars-conferences/Skewness-Preference.pdf)
- The skew does not mean profit: the same authors stress that most studies find technical rules unprofitable [FT] — [same](https://www.unsw.edu.au/business/sites/default/files/seminars-conferences/Skewness-Preference.pdf)

**What is being sold when a rebound is capped**
- Daniel and Moskowitz (1927–2013): after a negative 24-month market return, the past-loser decile has a market beta of 1.56 in down months but 2.16 in up months, i.e. it behaves like a call option on the market. In March–May 2009 the loser decile rose 163% while the market rose 26% [FT] — [Momentum Crashes](https://business.columbia.edu/sites/default/files-efs/pubfiles/4607/mom11.pdf)
- Over the full sample, however, past losers are poor holdings: −2.5% per year in excess return against +7.6% for the market [FT] — [same](https://business.columbia.edu/sites/default/files-efs/pubfiles/4607/mom11.pdf)
- Most individual stocks underperform T-bills over their lifetime (58%), and 4% of companies explain the whole net gain of the US market since 1926 [SN] — [Bessembinder 2018](https://wpcarey.asu.edu/sites/default/files/2021-10/do-stocks-outperform-treasury-bills.pdf)

**Disposition effect**
- Odean (10,000 discount-brokerage accounts, 1987–1993): winners that were sold beat paper losers that were kept, by 1.03 percentage points over the next 84 trading days, 3.41 over 252 and 3.58 over 504 (p = 0.002, 0.001, 0.014) [FT] — [Odean 1998](https://faculty.haas.berkeley.edu/odean/papers%20current%20versions/areinvestorsreluctant.pdf)
- Professional managers also sell badly: their sales lag a random-sale benchmark by roughly 70–80 basis points per year, depending on the paper version [SN] — [Akepanidtaworn et al.](https://nber.org/papers/w29076)

**Optimal take-profit theory**
- Leung and Li (mean-reverting price, theory): the optimal take-profit strictly falls as the stop-loss is moved closer. Stops and targets cannot be tuned separately [FT] — [arXiv 1411.5062](https://arxiv.org/pdf/1411.5062)
- Carr and López de Prado (simulated mean-reverting prices, upper/lower/time barriers): with a positive expected move, the best region is a narrow take-profit with a wide stop. As the mean-reversion half-life lengthens, the optimal target falls (centred near 6, then 5, then 3, in their units) and the Sharpe ratio drops (about 12, 9, 2.7, 0.8). Near a random walk there is no optimum, and a "best" rule from a backtest is overfitting [FT] — [arXiv 1408.1159](https://www.arxiv.org/pdf/1408.1159)

**How long does the rebound edge last?**
- Dai, Medhat, Novy-Marx and Rizova (US 1973–2021): among high-volatility stocks, the past 21-day return predicts reversal for only about **two weeks**, against almost three months for low-volatility stocks. Reversals also end after about two weeks in high-turnover stocks but continue for almost three months in low-turnover stocks [FT] — [Reversals and the returns to liquidity provision](https://mysimon.rochester.edu/novy-marx/research/RRLP.pdf)

**Partial profit-taking and trailing exits after a gain**
- No peer-reviewed test of partial profit-taking on individual stocks was found. One practitioner backtest (Australian stocks, 25% trailing stop) reports that every partial profit-take lowered the return of a trend system [SN] — [Enlightened Stock Trading](https://enlightenedstocktrading.com/trend-following-profit-targets-do-they-work)
- A practitioner test on S&P indices found that targets raise the win rate, trailing stops raise the average-gain/average-loss ratio, and using both together was worst [SN] — [StockCharts](https://my.stockcharts.com/articles/arthurhill/2017/05/systemtrader---trailing-stops-versus-profit-targets-for-a-moving-average-crossover-system.html)

### Inferences
- **An 88% win rate is not evidence of skill.** [TOY] +10% target, 126 days, zero drift: 82% hit the target and the rest lose 47% on average, mean 0. With +30% annual drift: 87% hit, losers −43%. The strategy's 88% / −40% is close to this mechanical shape. The edge is only the few points above break-even.
- **Break-even arithmetic.** Net win = 10 − 0.9 = 9.1%; net loss ≈ 40.9%. Break-even win rate ≈ 81.8%. At 88% the net mean is about +3.1%, at 85% +1.6%, at 80% −0.9%.
- **Exit rules mainly move the shape; drift sets the mean.** [TOY] 126 days, gross:

| Rule | Mean, drift +30% | Mean, drift 0 | Mean, drift −30% | Skew (drift 0) | Share losing >30% (drift 0) | Worst 5% (drift 0) |
|---|---|---|---|---|---|---|
| +5% target | +1.6% | 0 | −1.9% | −3.3 | 8% | −48% |
| **+10% target (now)** | **+2.9%** | **0** | **−3.4%** | **−2.1** | **14%** | **−59%** |
| +10%, 189 days | +3.4% | 0 | −4.1% | −2.3 | 13% | −66% |
| 10%→0% declining | +2.7% | 0 | −3.1% | −2.3 | 13% | −59% |
| +20% target | +5.2% | 0 | −5.8% | −1.2 | 23% | −64% |
| +30% target | +7.1% | 0 | −7.6% | −0.7 | 29% | −66% |
| Half at +10%, half at +30% | +5.0% | 0 | −5.5% | −1.2 | 15% | −59% |
| Half at +10%, half held to day 126 | +9.6% | 0 | −8.6% | +1.0 | 15% | −59% |
| 20% trailing stop on closes, no target | +4.4% | 0 | −3.6% | +4.4 | 0% | −23% |
| +10% target and −20% stop | +1.1% | 0 | −1.1% | −0.8 | 0% | −24% |

  Higher targets use more capital-days (31 days on average for +10%, 53 for +20%, 70 for +30%, at +30% drift), so compare them per capital-day as well as per trade.
- **The 189-day result is probably extra market exposure, not tail containment.** In the toy, extension raises the mean only if drift is positive, makes the average loser worse (−43% to −50%) and leaves the share of >30% losers about the same. The project's improvement in both periods [OWN-DATA] is encouraging, but it should be judged on worst-5% basket outcomes and profit per capital-day.
- **The declining target behaves like insurance.** In the toy it helps when drift is negative and costs a little when drift is positive. That matches the project's split (better 2021–2026, slightly worse 2013–2020) [OWN-DATA]. Choosing it is a choice of regime, not a free gain.
- **Two edges with different clocks.** The stock-level reversal appears to fade in about two weeks; what remains for months is mostly market and loser-beta recovery. This explains why longer holding can help in recoveries and hurt in a 2022-type market.
- **Split exit is the cleanest compromise to test:** sell half at +10%, leave half with a higher target or a wide trailing exit. Cost: the 7 USD minimum binds below about 1,556 USD. Two 1,000-USD-plus sales cost 14 USD or more against roughly 10 USD for one, or about 0.2% of the position. That is affordable at 2,000 USD, not at 1,000 USD.

### Gaps
- No peer-reviewed study tests take-profit levels, declining targets or partial exits on high-volatility stocks bought on high-VIX days.
- The Han–Zhou–Zhu loser result is inferred from a table built for shorts; it should be replicated on the project's own VIX-day trades.
- The published version of Han–Zhou–Zhu was not read; figures may differ.

## 2. Stop-loss at the individual stock level

### Takeaway
The literature agrees with the project's 14 negative tests. Stops help where returns trend (momentum winners) and reduce variance, but in reverting, high-cost stocks they lower the mean. Only wide or trailing stops survive costs, and then as risk reduction rather than return improvement.

### Cited Findings
- Lo and Remorov (US stocks, daily): tight stops generally underperform buy-and-hold, mainly because of trading costs; they can outperform for stocks with strong positive serial correlation; downside risk falls only modestly [AB] — [Remorov thesis, MIT](https://dspace.mit.edu/handle/1721.1/107017)
- Summary of the 2015 version: 1964–2014, stops of 0 to −6% daily and 0 to −14% over 10 days, 0.2% cost. Wide 10-day stops roughly matched buy-and-hold after risk adjustment; tight daily stops lost because of costs and *negative* autocorrelation [SN] — [CXO Advisory](https://www.cxoadvisory.com/equity-premium/stop-losses-on-stock-positions-in-depth)
- Waiting one day before executing a tight stop did better than immediate execution, because prices bounced back during the delay [SN] — [abstract page](https://www.bohrium.com/en/paper-details/stop-loss-strategies-with-serial-correlation-regime-switching-and-transaction-costs/811025757466787840-8235)
- Dai, Marshall, Nguyen and Visaltanachoti (2021): trailing stops earn **lower mean returns** but cut total and downside risk, especially in declining markets. Costs remove the benefit of tight thresholds; wide ones remain useful [AB] — [International Review of Finance](https://econpapers.repec.org/RePEc:bla:irvfin:v:21:y:2021:i:4:p:1334-1352)
- The same study covers 25,997 US stocks including delisted ones, 1926–2016, with 1%, 5%, 10% and 20% thresholds [SN] — [CXO Advisory](https://www.cxoadvisory.com/technical-trading/trailing-stop-loss-effectiveness-for-stocks). After costs, the downside benefit disappears for stops tighter than 10% [SN] — [AUT](https://acfr.aut.ac.nz/research/using-trailing-stop-loss-rules-to-reduce-risk)
- **Contrary evidence for volatile stocks:** "Lottery stocks and stop-loss rules" (2023) reports that stops improve risk-adjusted returns of lottery-type stocks, mainly in falling markets, and survive costs [AB] — [Global Finance Journal](https://ideas.repec.org/a/eee/glofin/v56y2023ics1044028322000503.html)
- Han, Zhou and Zhu: for past *winners*, a 10% stop cut the worst month from −33.06% to −12.87% with the mean almost unchanged (1.24% to 1.27% per month). A 15% stop lowered the mean to 1.05%. About 30% of winners were stopped per month. Gross of costs [FT] — [working paper](https://forum.valuepickr.com/uploads/short-url/pZjwmAYhGmHwiZhz9LPbZW5yR6r.pdf)
- Stops do not cap the loss exactly: overnight jumps fill at the open, so the 10% stop still had a −12.87% worst month at *portfolio* level [FT] — [same](https://forum.valuepickr.com/uploads/short-url/pZjwmAYhGmHwiZhz9LPbZW5yR6r.pdf)
- Kaminski and Lo: if returns are unpredictable, a stop lowers expected return; it can help under momentum or regime switching [SN] — [MIT](https://dspace.mit.edu/handle/1721.1/114876)

### Inferences
- Reconciling the sources: the lottery-stock paper compares with holding those stocks unconditionally, and such stocks have poor average returns. This strategy buys them only on panic days, when short-term reversal is strongest. A stop there sells into the rebound it was meant to catch.
- A fixed stop together with a +10% cap is the worst theoretical pairing: gains stay capped and the extra stopped trades must be paid for. [TOY] it cut the mean from +2.9% to +1.1% (drift +30%), although losses over 30% vanished.
- The stop variants most worth one last test are those the 14 earlier ones may not include: (a) a **trailing exit only after a gain** (on the uncapped half), (b) a wide stop of 25% or more checked on the close and executed one day later, (c) a stop active only in a market downtrend. If (b) or (c) fails, the stop question can be closed.
- If a hard limit on loss per name is wanted for its own sake, a smaller position gives it without selling at the low.

### Gaps
- Full texts of Lo–Remorov, Dai et al. and the lottery-stock paper were not accessible (repositories refused or failed), so effect sizes by volatility group are missing.
- No study was found that measures how often single stocks gap through stops or the average slippage.

## 3. Averaging in and staged entry

### Takeaway
Staging cuts the worst outcomes and costs average return; it helps only if the decline continues. Spreading money across *different* signal episodes and names is better supported than adding to a falling name.

### Cited Findings
- Vanguard (1976–2022): investing at once beat a three-month staged entry 68% of the time after one year. The median advantage was 2.2% for 100% equity. In the worst 5% of cases staging did better [FT] — [Vanguard 2023](https://corporate.vanguard.com/content/dam/corp/research/pdf/cost_averaging_invest_now_or_temporarily_hold_your_cash.pdf)
- The longer the staging period, the larger the opportunity cost; the lump-sum hit ratio in the US rose from 66.4% (3-month split) to 69.9% (4-month split) in the cross-market table [FT] — [same](https://corporate.vanguard.com/content/dam/corp/research/pdf/cost_averaging_invest_now_or_temporarily_hold_your_cash.pdf)
- AQR tested 196 buy-the-dip rules on the S&P 500 (1965–Sept 2025, gross). Average Sharpe ratio 0.04 below passive, over 60% of rules worse than passive, average alpha 0.5% per year, and only 16 of 196 statistically significant. They note that "doubling down" would look like a mix of the 5% and 10% dip rules [FT] — [Hold the Dip, Dec 2025](https://www.aqr.com/-/media/AQR/Documents/Alternative-Thinking/AQR-Alternative-Thinking---Hold-the-Dip.pdf?sc_lang=en)
- Dip buying works in short declines and fails in long ones. Average of the rules: −34.0% in 2007–09, −14.7% in 2000–02, −17.3% in Feb–Mar 2020, −7.7% in 2022 [FT] — [same](https://www.aqr.com/-/media/AQR/Documents/Alternative-Thinking/AQR-Alternative-Thinking---Hold-the-Dip.pdf?sc_lang=en)
- Javier Estrada (1871–2025, before costs) also finds no statistically meaningful risk-adjusted gain from dip buying [SN] — [IESE](https://blog.iese.edu/jestrada/files/2026/06/BTD-USA.pdf)
- Individual investors tend to add to positions that have fallen, and this does not reliably improve returns [SN] — [Odean, Strahilevitz, Barber](https://www.psychologytoday.com/sites/default/files/attachments/92349/once-burned-jmr.pdf)
- Contrary: fund managers who add to losing positions tended to outperform afterwards [SN] — [Alpha Architect](https://alphaarchitect.com/2014/11/does-doubling-down-work/)

### Inferences
- The index results are unconditional on VIX and are not about single volatile stocks, so they do not refute the project's VIX signal. They do show that the weakness is the long bear market, matching the project's bad months (Nov 2021, early 2022) [OWN-DATA].
- Averaging down in one name concentrates money in exactly the stocks heading to −40%. It improves the win rate (the target gets closer) and enlarges the rare loss, so it deepens the problem being solved.
- Better form: **an episode budget.** Commit at most one third to one half of the capital to one VIX episode, and release further tranches into *new* names after a set time (for example 3–4 weeks) if the signal persists.
- Fees argue against tranches within a name: three buys of 667 USD cost 21 USD against 9 USD for one buy of 2,000 USD, or +0.6% of the position, about a fifth of the estimated net edge.

### Gaps
- No study of staged entry conditional on VIX ≥ 24.5, or of staged entry in individual high-volatility stocks, was found.

## 4. Position sizing and diversification for negatively skewed payoffs

### Takeaway
This is the strongest lever: it limits damage at almost no cost in average return. Losses cluster in time, so the number of independent *episodes* matters more than the number of names, and sizing should assume a win rate well below the measured 88%.

### Cited Findings
- Project data, 2021–2026 VIX days: worst-5% basket outcome −47% (1 stock), −15% (10 stocks, one day), −13% (20 stocks, one day), **−6% (20 stocks over 10 months)**. The large-loser share ranged from 2% to 41% by entry month [OWN-DATA] — [irodalomkutatas.md](file:///C:/Users/biote/Claude%20Code/StockSimulator/irodalomkutatas.md)
- Turlakov (toy model with a rare large loss): tail loss and negative skew both reduce the optimal Kelly fraction and can make growth negative for realistic parameters, which justifies fractional Kelly [FT] — [Leverage and Uncertainty](https://arxiv.org/pdf/1612.07194)
- A fractional Kelly bet is equivalent to a full Kelly bet that uses shrunken return estimates [SN] — [arXiv 2503.17927](https://www.arxiv.org/pdf/2503.17927)
- Diversification reduces skewness more slowly than variance or kurtosis: skewness is the hardest of the three to diversify [SN] — [Kim, Bang 2018](https://ideas.repec.org/a/eee/glofin/v35y2018icp147-156.html)
- Portfolios of few stocks tend to be positively skewed and large ones negatively skewed, and co-movement rises in bear markets [SN] — [CFA Institute digest](https://rpc.cfainstitute.org/research/cfa-digest/2016/12/diversification-gambling-and-market-forces-digest-summary)
- Market, industry and idiosyncratic volatility all jumped together in 2008–09 and 2020–21 [SN] — [Campbell, Lettau, Malkiel, Xu 2022](https://www.nber.org/papers/w29916)
- Even a market-neutral reversal book can be hit at once: a simulated version at 8:1 leverage would have lost 4.64%, 11.33% and 11.43% on 7–9 August 2007, over a quarter of its capital in three days. Much came back on 10 August, and the unlevered strategy lost only 0.43% over the week. **Those forced to cut on day three locked in the loss** [FT for numbers; last sentence is my reading] — [Khandani, Lo](https://w4.stern.nyu.edu/finance/docs/pdfs/Seminars/083w-lo.pdf)

### Inferences
- **Kelly is extremely sensitive here.** [TOY] If all positions won or lost together (a conservative bound), full Kelly is 83% of capital at an 88% win rate, 43% at 85%, and 0% at 81.8%. Three points of error halve it. Since the sample lacks failed companies, the true win rate is probably lower than measured.
- **Worst-episode arithmetic.** At a 41% loser share (the project's worst month) the mean result is about −11% on deployed money. Capital risked per episode × 11% is the loss to plan for: 50% deployed means about −6% of the account, 100% about −11%. A worse regime than 2022 is possible.
- **Episodes beat names.** [TOY] 20 positions with an average 12% loser share whose monthly level varies (s.d. 10 points): worst-1% outcome −16% in one episode, −8% over 5 episodes, −6% over 10. The mean is the same.
- **Practical rule set:** (1) equal-dollar positions of at most 2–5% of strategy capital, (2) at least 15–20 names before full deployment, (3) a cap per episode, (4) a cap per sector, since biotech or software names can fail together, (5) keep the order size above 1,556 USD so the minimum fee does not bind. With small capital, rules 1 and 5 conflict: 20 positions of 2,000 USD need 40,000 USD; with less, use fewer positions per episode, not smaller ones.
- Inverse-volatility weighting barely helped [OWN-DATA], which is plausible: all names are already selected for high volatility and the losses share a common cause.

### Gaps
- No study was found that gives a required number of stocks for capped-gain, long-only panic baskets.
- Per-sector clustering of the project's losers has not been measured; it is a cheap check.

## 5. Hedging for a long-only investor

### Takeaway
Bought protection costs about as much as, or more than, this strategy's whole edge, and index hedges miss single-company failures. Holding less (cash) achieves the same reduction more cheaply.

### Cited Findings
- Israelov (AQR, 2019): puts were quite ineffective at reducing drawdowns compared with simply holding less equity. They work only if the drawdown lines up with the option period, and the volatility premium makes them worse [AB] — [Pathetic Protection](https://www.aqr.com/insights/research/white-papers/pathetic-protection-the-elusive-benefits-of-protective-puts)
- At equal compounded return, the put-protected portfolio had nearly three times the beta of the partly-cash portfolio, deeper drawdowns and a lower Sharpe ratio, but *less negative skew* and stronger rebounds [AB] — [CFA Institute digest](https://rpc.cfainstitute.org/research/cfa-digest/2019/06/dig-v49-n6-2)
- Quoted 250-day drawdown figures: −32.1% protected vs −20.9% partly in cash [SN] — [Advisor Perspectives](https://www.advisorperspectives.com/articles/2019/08/22/are-puts-efficient-at-protecting-downside-risk)
- Israelov and Nielsen (2015): buying hedged 5% out-of-the-money puts lost money at every VIX level. At average prices, a crash the size of October 1987 would be needed about every 10 years to break even [AB] — [CFA Institute digest](https://rpc.cfainstitute.org/research/cfa-digest/2015/12/still-not-cheap-portfolio-protection-in-calm-markets-digest-summary)
- Put buying lowered returns by about 2.5 percentage points per year and the Sharpe ratio from 0.37 to 0.21 (2006–June 2014) [SN; secondary summary] — [Alpha Architect](https://alphaarchitect.com/2016/11/in-calm-markets-should-we-buy-cheap-put-protection/)
- Cboe's monthly 5% put-protection index had a maximum drawdown of −38.9% against −51.0% for the S&P 500 (July 1986–June 2023). It had 18 monthly falls of 6% or more against 35 for the index [SN] — [Cboe](https://www.cboe.com/insights/posts/benchmark-indices-series-hedging-downside-exposure-with-pput-cll-and-cllz-indices)
- The higher the expected volatility of VIX, the lower the later returns of tail hedges (next 3–4 weeks): protection is dearest just after panic starts [SN] — [Federal Reserve, Park 2013](https://www.federalreserve.gov/pubs/feds/2013/201354/index.html)
- VIX futures products lose value through roll costs [SN] — [CFA Institute blog](https://blogs.cfainstitute.org/blog/2014/02/12/doing-what-it-says-on-the-tin-the-value-of-volatility-etps/). In one study a VIXY hedge reduced risk but also return and Sharpe ratio [SN] — [Quantpedia](https://quantpedia.com/hedging-tail-risk-with-robust-vixy-models/)
- A Financial Analysts Journal paper concludes that levered and inverse exchange-traded products are not effective hedges beyond one day [SN] — [FAJ 2020](https://rpc.cfainstitute.org/research/financial-analysts-journal/2020/levered-and-inverse-exchange-traded-products). ProShares, which sells them, disputes this for usual hedging horizons [SN; conflict of interest] — [ProShares](https://www.proshares.com/browse-all-insights/insights/why-hedge-with-inverse-etfs)
- Option sellers demand more for volatile stocks: hedged option returns fall as the stock's own volatility rises [SN, via a later paper] — [core.ac.uk](https://core.ac.uk/download/228186699.pdf)

### Inferences
- **Own-stock puts are ruled out by arithmetic.** [TOY, Black–Scholes, 4% rate, no spread] At 80% volatility a six-month put costs about 10.8% of the position at a strike 20% below the price, and 4.0% at 40% below. A 20%/40% put spread costs about 6.9%. The maximum net gain is 9.1% and the estimated mean about 3%.
- **Index puts are nearly as bad on signal days.** At 28% implied volatility a six-month index put costs about 4.7% (5% below the market) or 3.0% (10% below) of the hedged amount; a three-month 10% put about 1.5%. Each is of the order of the whole net edge.
- **Coverage mismatch.** An index hedge pays only when the index is below the strike at the right time. It can soften the common component (the clustered bad months) but not a company that fails alone. An index short also removes the market rebound, which section 1 suggests is a large part of the profit.
- **Cash is the efficient hedge.** Keeping 50% in T-bills halves the loss with no premium, earns interest, and leaves money for the next episode.
- If some convexity is wanted, AQR's numbers point to trend following rather than puts: a trend index averaged +28.6% across the four worst S&P drawdowns since 2000, where dip buying averaged −18.4% ([Hold the Dip](https://www.aqr.com/-/media/AQR/Documents/Alternative-Thinking/AQR-Alternative-Thinking---Hold-the-Dip.pdf?sc_lang=en) [FT]). It failed in the fast 2020 fall (−2.4%), AQR sells such products, and the index holds managed futures rather than US stocks.

### Gaps
- No reliable long-run annual cost figure for the Cboe put-protection index against the S&P 500 was obtained.
- Real option quotes for the project's stocks were not checked. Wide spreads would make the costs above worse.

## 6. Comparable strategies and how their rare losses are contained

### Takeaway
Reversal books, volatility sellers and high-yield lenders do not rely on stops or on predicting the individual failure. They rely on many small positions, short holding periods, low leverage, exposure cuts by regime, and reserve capital. This strategy has the many-small-losses logic of those books but a much longer holding period and no short side.

### Cited Findings

**Reversal / liquidity provision**
- Nagel (1998–2010): a diversified long–short reversal strategy rebalanced daily over five days earned 0.30% per day with **positive** skew (+3.02), a worst day of −3.88%, and no losing three-month period (gross, transaction prices). With bid–ask midpoints: 0.18% per day, worst three months −2.13% [FT] — [Evaporating Liquidity, July 2011 draft](https://static1.squarespace.com/static/5e6033a4ea02d801f37e15bb/t/5f5aac1e68856c4ec5b39d6c/1599777823238/Nagel_LiqSupply_9a.pdf)
- The expected return rose almost ten-fold into Q4 2008 but the Sharpe ratio only doubled: high VIX brings more reward *and* more risk [FT] — [same](https://static1.squarespace.com/static/5e6033a4ea02d801f37e15bb/t/5f5aac1e68856c4ec5b39d6c/1599777823238/Nagel_LiqSupply_9a.pdf)
- Drechsler, Moreira and Savov: liquidity providers are implicitly short a straddle, and reversal strategies lose when volatility jumps [SN] — [NBER conference paper](https://conference.nber.org/conf_papers/f103855/f103855.pdf)

**Momentum (mirror image: crashes when losers rebound)**
- Momentum crashes are partly predictable from past market decline plus high volatility. Scaling exposure by forecast mean and variance roughly doubled alpha and Sharpe ratio [FT for abstract and section 3] — [Daniel, Moskowitz](https://business.columbia.edu/sites/default/files-efs/pubfiles/4607/mom11.pdf)

**Short volatility**
- A 2025 arXiv study of S&P put-writing compares Kelly, VIX-based and hybrid sizing and argues that poor sizing can ruin a strategy with positive expected return. In the single out-of-sample year (2024) the higher-return hybrids had return/volatility of about 1.25, *below* buy-and-hold (1.90) and the Cboe PutWrite index (2.75). Conservative far out-of-the-money versions had drawdowns under 1% but returns of only about 6% [HTML text read through an extraction tool; not peer reviewed] — [Sizing the Risk](https://arxiv.org/html/2508.16598v1)

**High-yield credit**
- Defaulted bonds lost about 42.7% of principal in 1977–88, but the annual default loss averaged only about 1.6% of the portfolio. Industry diversification alone was not enough [SN, old data] — [FAJ 1989](https://rpc.cfainstitute.org/research/financial-analysts-journal/1989/high-yield-default-losses-and-the-return-performance-of-bankrupt-debt)

### Inferences
- **Why does Nagel's reversal book have positive skew and this one negative?** Three design differences: hundreds of names instead of a few, five-day holding instead of up to 126 days, and a short side. A long-only individual can copy only the first, and partly the second. Costs block the second: at 0.9% per round trip, a five-day version needs a far larger edge per trade.
- A loss of about 40% per failure is normal in credit too. What makes it bearable there is that each failure is a small share of the book and that coupons are collected on many names. The equivalent here is position size and episode spreading.
- **Regime scaling is the main untested lever.** The failure mode named by AQR (long decline) and the project's bad months point the same way. Candidate pre-set rules: half exposure when the S&P 500 or Nasdaq is below its 200-day average *and* the signal has been on for more than some weeks; or a cap on total open positions, so old losers block new buying. There are very few independent episodes, so fix one simple rule in advance and do not search over many.

#### Ranked shortlist (synthesis; costs are estimates)

| # | Design | Effect on large losses | Cost in expected return | Evidence |
|---|---|---|---|---|
| 1 | Spread over names and episodes; cap capital per episode | Large: worst-5% from −15% to −6% in project data | Near zero per trade; idle cash between episodes | Strong (project data, theory, comparable strategies) |
| 2 | Size for an 80–85% win rate, not 88%; max 2–5% per name; cash reserve | Proportional | Proportional; growth-optimal if the edge is overstated | Strong in theory |
| 3 | Split exit: half at +10%, half with a higher target or a trailing exit after the gain | Does not reduce losers; adds large winners that pay for them | Likely positive in recoveries, negative in long bear markets; about 0.2% extra fees | Moderate (Han–Zhou–Zhu loser table, skew studies); needs a project test |
| 4 | Declining target 10%→0% | Small | Small cost in strong markets, small gain in weak ones | Weak to moderate (project data, theory) |
| 5 | Hold to 189 days | None or slightly worse per loser | Positive if drift is positive | Project data only; compare per capital-day |
| 6 | Regime-scaled exposure in prolonged downtrends | Potentially large | Misses some fast recoveries | Moderate elsewhere, untested here; overfitting risk |
| 7 | Wide (≥25%) or delayed stop | Cuts the far tail | Negative on average | Literature mostly negative for reverting stocks |
| 8 | Index puts, VIX products, inverse ETFs | Partial, common part only | Around the size of the edge | Negative |
| 9 | Own-stock puts; averaging down in one name | Full / makes it worse | Exceeds the edge / fees and concentration | Negative |

#### Suggested test protocol
- Test only items 3–6, with one pre-set version each, choosing on 2013–2020 and checking once on 2021–2026. The later period has already been seen by earlier work, so treat it as weak confirmation.
- Report for each: net mean per trade, **net profit per capital-day**, worst-5% and worst-1% for 20-name baskets over 10 months, and results by episode. Win rate should not be a decision measure, because the target level sets it mechanically.
- Bootstrap by *episode* or month, not by trade, because losses cluster.

### Gaps
- No source documents how practitioners contain losses in a *long-only, capped-gain* panic-buying strategy; the analogies above come from long–short, option and credit books.
- Evidence on high-yield issuer limits and position caps was not found beyond general guidance.
- The project data omit delisted companies, so the true loser share and average loss are likely worse than used in all arithmetic here.
