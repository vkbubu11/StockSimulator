# Market-based signals for large individual-stock losses (30-50%+ within 1-6 months)

Compiled 2026-12-15. Adds to `irodalomkutatas.md`; does not repeat it.

Labels: **[T]** = results read in the full text (key sections and tables, not every page). **[K]** = abstract, search snippet or secondary summary only. **IS** = in-sample or plain portfolio sort; **OOS** = out-of-sample forecast. **[own]** = computed here from the project's own panel.

Most papers below measure *mean returns*, not crash frequency. Where a paper measures crashes directly, this is stated.

## 1. Short selling and securities lending

### Takeaway
The stock borrow fee is the strongest market-based signal found, it has not decayed, and it is strong exactly in small, volatile, recent-period stocks. But its free history does not exist, its spread vanished in the 2008/09 panic rebound, and no source reports how often high-fee stocks crash. The free substitutes (short interest, short volume) carry much smaller effects, too small to rank individual crashes.

### Cited Findings

**Borrow fee**
- US common stocks sorted monthly by Markit fee, 2010:01-2025:06, value-weighted. Stocks with fee above 50%/yr: CAPM alpha **-81.4%/yr** (t = -5.87). Stocks in the 6th portfolio (10-20%, average fee about 13.5%): **-30.9%/yr**. Alpha is about minus one times the fee. IS portfolio sort on lagged fees; preliminary working paper, Oct 2025. [T] — [Daniel, Klos, Rottke 2025](https://pure.uva.nl/ws/files/276337956/ssrn-5673691.pdf)
- High fees have become common: fee above 1%/yr for 10% of stocks in June 2003 and 43% in July 2022; fee above 10%/yr for a handful in 2003 and just under 20% in August 2023. The over-50% group grew from under 10 names in 2010 to over 200 by the end of the sample. [T] — [Daniel, Klos, Rottke 2025](https://pure.uva.nl/ws/files/276337956/ssrn-5673691.pdf)
- Timing: the authors see no clear time trend in these returns, but most losses in the 10-50% fee group fell in 2022-2025. That group also had a short, volatile rebound after its 2014-2020 decline. [T] — [Daniel, Klos, Rottke 2025](https://pure.uva.nl/ws/files/276337956/ssrn-5673691.pdf)
- Comparison with 102 anomalies, 2006-2019, long-short return per month, top/bottom 10%: loan fee **1.17%**, short interest ratio 0.68%, days-to-cover 0.57%. Top/bottom 1%: 3.63%, 1.91%, 0.76%. The result survives removing microcaps. IS sorts, 2020 draft. [T] — [Engelberg et al. 2020 draft](https://uncipc.org/wp-content/uploads/2021/05/The-Loan-Fee-Anomaly.pdf)
- The published version reports 4.01% per month and a Sharpe ratio of 0.66; the definition behind the larger number was not checked. [K] — [Management Science 2025](https://ideas.repec.org/a/inm/ormnsc/v71y2025i7p5529-5551.html)
- **Panic behaviour (negative result):** in late 2008/early 2009 and late 2018/early 2019 (both large market falls with rising volatility), and in late 2013/early 2014, the loan-fee spread fell to near zero. In 2008/09 and 2013/14 this was because the high-fee stocks had a strong positive shock. [T] — [Engelberg et al. 2020 draft](https://uncipc.org/wp-content/uploads/2021/05/The-Loan-Fee-Anomaly.pdf)
- Anomalies live in high-fee stocks: across 162 anomalies the average long-short return is 0.15%/month before fees and about -0.02% after; excluding the 12% of stock-dates with high fees leaves no profit even before fees. [K] — [Muravyev, Pearson, Pollet](https://conference.nber.org/conf_papers/f184100/f184100.pdf); [published listing](https://experts.illinois.edu/en/publications/anomalies-and-their-short-sale-costs/)

**Short interest within high-volatility stocks (closest match to the user's universe)**
- Top idiosyncratic-volatility quintile, July 1991-Dec 2012, price above $5 at entry, microcaps removed. Lowest days-to-cover fifth: five-factor alpha **+0.95%/month**. Highest fifth: **-0.71%/month**. Average returns 22.0% vs 1.3% per year. IS. [T] — [Jordan, Riley 2014](https://business.gwu.edu/sites/g/files/zaxdzs5326/files/downloads/Finance_Seminar_Nov21_The-Long-and-Short-of-the-Vol-Anomaly.pdf)
- Using short interest / shares outstanding instead of days-to-cover gives "similar, albeit weaker" results. Value-weighting roughly halves the alpha gap (0.96%/month vs 1.67%). [T] — [Jordan, Riley 2014](https://business.gwu.edu/sites/g/files/zaxdzs5326/files/downloads/Finance_Seminar_Nov21_The-Long-and-Short-of-the-Vol-Anomaly.pdf)
- Panic evidence: the high-volatility/low-short-interest group fell from $0.85 to $0.38 between August 2008 and February 2009 (market $0.96 to $0.55), then gained 213% to year-end 2009 (market 58%). So low short interest did not protect against the crash; it marked stocks that rebounded. The paper does not give the matching high-short-interest rebound in the text read. [T] — [Jordan, Riley 2014](https://business.gwu.edu/sites/g/files/zaxdzs5326/files/downloads/Finance_Seminar_Nov21_The-Long-and-Short-of-the-Vol-Anomaly.pdf)

**Short interest combined with low institutional ownership**
- "Constrained" = bottom 30% institutional ownership and top 30% short interest ratio, 1980-2020, value-weighted. Market-adjusted return over the next 12 months: constrained past winners **-13%** (t = -4.96), constrained past losers **-19%**. Losers stop underperforming after year 1; winners lose a further 42% over years 2-5. IS. [T] — [Daniel, Klos, Rottke 2023, RFS](https://pure.uva.nl/ws/files/162685028/hhac075.pdf)

**Direct crash evidence**
- S&P 500 stocks, 1996-2022: one standard deviation more short interest/institutional ownership raises the chance of a 20% fall by 0.39 percentage points over 1 month (t > 4) and by 2.32 points over 12 months with option information included. IS. The same characteristics performed relatively poorly OOS. [T] — [Martin, Shi 2025](https://www.fmg.ac.uk/sites/default/files/2025-10/DP936.pdf)
- High short interest combined with low net income gave extra crash risk in the same study. IS. [T] — [Martin, Shi 2025](https://www.fmg.ac.uk/sites/default/files/2025-10/DP936.pdf)
- Higher short interest predicts higher one-year-ahead crash risk in US firms. [K] — [Callen, Fang 2015](https://ideas.repec.org/a/eee/jbfina/v60y2015icp181-194.html)

**Daily short volume**
- FINRA daily short volume, 2010-2015, extreme quintiles, next 20 days: **12.6%/yr** gap equal-weighted (t = 6.00), 6.0% value-weighted (t = 4.03). Stronger in small stocks (6.3 vs 2.2 basis points per day in large ones) and in low-institutional-ownership stocks. The effect decays slowly and lasts up to a year. [T] — [Wang, Yan, Zheng 2020, JFE](https://www.lehigh.edu/~xuy219/research/Short_Final_Version.pdf)
- Null result from the same paper: *abnormal* short-term short volume predicts neither returns nor bad news; only the persistent level does. [T] — [Wang, Yan, Zheng 2020, JFE](https://www.lehigh.edu/~xuy219/research/Short_Final_Version.pdf)

**Failures to deliver**
- A 2016 paper on Russell 3000 stocks reports negative abnormal returns around large fails. Only a listing was seen. [K] — [Scribd copy](https://www.scribd.com/document/353081613/2016-Informed-Short-Selling-Fails-To-Deliver-And-Abnormal-Returns)
- The SEC itself warns that fails are not necessarily the result of short selling. [K] — [SEC fails data](https://www.sec.gov/data/foiadocsfailsdatahtm)

### Inferences
- **Why a significant return signal can still show an AUC near 0.5.** [own] Assume 80% annual volatility, so about 57% over 126 days, and a normal shift in mean. A -0.71%/month alpha (Jordan-Riley) is about -4 points in six months: AUC about **0.52**. A -31%/yr alpha (fee 10-20%) is about -15 points: AUC about **0.58**. A -81%/yr alpha (fee above 50%) is about -41 points: AUC about **0.70**. This is rough, but it fits the project's null result on days-to-cover. That null does not contradict the literature.
- Only a very high borrow fee is large enough to matter for single names, and it works as an *exclusion flag*, not a ranking.
- The relevant group may be common here: these are small, volatile, retail-held names, the type in which fees are high.
- The 2008/09 result is a real warning for this strategy: high-fee names can be among the strongest rebounders after a panic. With a +10% limit sell, many of them may reach the target before they fall.

### Gaps
- No source found that reports crash *frequency* (30-50%+ falls) by fee group or by utilisation.
- Utilisation as a separate predictor: nothing usable found.
- No post-2015 test of failures to deliver or daily short volume was found.
- [Drechsler, Drechsler](https://www.nber.org/papers/w20282.pdf) refused access (403); not read.

## 2. Options

### Takeaway
Option prices do forecast single-stock crashes OOS, including in S&P 500 stocks over 1996-2022, but mostly through the plain level of volatility. Skew has decayed, put-call parity signals are largely the borrow fee in disguise, and the free option history covers only about 5-27% of this strategy's candidates.

### Cited Findings
- **Option-implied crash bound (direct crash forecast, OOS).** S&P 500 stocks, 1996-2022. For a 30% fall, R² is 3.9% at 1 month, 5.4% at 3 months, 5.2% at 6 months, 3.9% at 12 months (IS). Without any estimated parameter, the bound beat raw risk-neutral probabilities and regularised models with 15 characteristics at every horizon (OOS, 20% falls). [T] — [Martin, Shi 2025](https://www.fmg.ac.uk/sites/default/files/2025-10/DP936.pdf)
- In the same study, 15 characteristics together reached R² 4.5% for 1-month 20% falls against about 5.7% for the bound alone. Past volatility was by far the strongest characteristic: +2.27 points per standard deviation. [T] — [Martin, Shi 2025](https://www.fmg.ac.uk/sites/default/files/2025-10/DP936.pdf)
- **In panics:** raw risk-neutral crash probabilities overstate risk most at times of market stress. In the sub-periods with the 2008 crisis and Covid, their coefficients at 3-12 months were not distinguishable from zero. Models refitted on recent data got worse after the crisis. The adjusted bound stayed significant in all nine sub-periods. [T] — [Martin, Shi 2025](https://www.fmg.ac.uk/sites/default/files/2025-10/DP936.pdf)
- **5-day crashes in all optionable stocks, 2015-2026 (OOS):** AUC 0.706 in 2015-2019, **0.561 in 2020-2022**, 0.665 in 2023-2026; base rates only 0.5-0.7%. Preprint, not peer reviewed. The crash definition is relative to each stock's own volatility, so it is not a fixed 30% loss. [T] — [Li, Wang 2026](https://arxiv.org/pdf/2608.26115)
- **Skew/smirk decay:** next-month return coefficient -0.0234 (t = -5.5) in 2015-2019, -0.0150 (t = -4.2) in 2020-2022, **-0.0060 (t = -1.5)** in 2023-2026. At three months the sign reversed in 2023-2026. The steepest-minus-flattest quintile gap was -4.9%/yr in 2015-2017, about half the 1996-2005 figure. [T] — [Li, Wang 2026](https://arxiv.org/pdf/2608.26115); original: [Xing, Zhang, Zhao 2010](https://www.cambridge.org/core/journals/journal-of-financial-and-quantitative-analysis/article/what-does-the-individual-option-volatility-smirk-tell-us-about-future-equity-returns/ECFD16BA9ACBDC8D577D1BD866FBEA72) [K]
- **Put-call parity deviation** (call minus put implied volatility) stayed significant in all three periods (t between 4 and 7). [T] — [Li, Wang 2026](https://arxiv.org/pdf/2608.26115)
- **But this is mostly the borrow fee.** After adjusting for fees, or after excluding stocks with fees above 1%, predictability of the volatility spread and skew falls by about two-thirds. It is concentrated in the worst decile. [T] — [Muravyev, Pearson, Pollet 2022 draft](https://www.aeaweb.org/conference/2023/program/paper/RsBt64RZ); published as [JFE 2025](https://ideas.repec.org/a/eee/jfinec/v172y2025ics0304405x25001618.html) [K]
- Independent confirmation: among easy-to-borrow stocks the put-call volatility spread has t = -1.12 (nothing). In the group hardest to short, the average fee was over 50% and the average put-call volatility gap 47%. Much of the one-month effect is a one-day microstructure artefact (t falls from -10.7 to -6.2 when one day is skipped). Incomplete draft, Dec 2019. [T, introduction only] — [Clements, Kalesnik, Linnainmaa 2019](https://benny.aeaweb.org/conference/2020/preliminary/paper/kGGBN5Q2)
- **Risk-neutral skewness: the sign is disputed.** Positive relation with later returns in 1996-2012, read as overpricing of the most negatively skewed stocks ([Stilger, Kostakis, Poon](https://econpapers.repec.org/RePEc:inm:ormnsc:v:63:y:2017:i:6:p:1814-1834) [K]); negative in [Conrad, Dittmar, Ghysels](https://pages.stern.nyu.edu/~dbackus/Disasters/ConradDittmarGhysels%20skewness%20Dec%2009.PDF) [K]; also negative in 2015-2026 ([Li, Wang 2026](https://arxiv.org/pdf/2608.26115) [T], t = -13.1, their own proxy).

### Inferences
- The useful option signal for this strategy is the **borrow fee implied by put-call parity**, not skew. It would be an exclusion flag for optionable names.
- Because the universe is already restricted to volatility of at least 80%, much of what implied volatility adds elsewhere is already used up by the filter.
- The S&P 500 evidence does not transfer automatically: those options are liquid, this universe's often are not.

### Gaps
- [Martin, Wagner] and [Kadan, Tang] forecast *expected returns*, not crashes; they are cited as related work in Martin-Shi and were not read.
- No study found on option-based crash forecasts for illiquid small caps at 1-6 months.

## 3. Retail attention, social media, lottery demand

### Takeaway
Heavy retail buying predicts losses over the next month, but the evidence is about averages over 20 days and the best data source closed in 2020. Reddit signals have little or unstable predictive power. This family is not a practical filter for six-month losses.

### Cited Findings
- Stocks most bought by Robinhood users each day: **-4.7% abnormal return over 20 days**. Published in the Journal of Finance 2022. [K] — [Barber, Huang, Odean, Schwarz](https://econpapers.repec.org/RePEc:bla:jfinan:v:77:y:2022:i:6:p:3141-3190)
- The most extreme herding events saw reversals of about 9%; holdings data cover May 2018 to August 2020. [K] — [UC Davis summary](https://www.ucdavis.edu/curiosity/blog/what-effect-brokerage-robinhood-having-stock-market)
- Direct crash evidence: the first mention of a ticker on Wallstreetbets raised its *modelled* crash risk, more so for small stocks; Robinhood users over-bought high-crash-risk stocks. Job-market paper. [T, parts] — [Yang 2022](https://www.aeaweb.org/conference/2023/program/paper/r7H9itiF)
- Wallstreetbets research posts predicted returns before the GameStop squeeze; this disappeared afterwards. [K] — [Bradley, Hanousek, Jame, Xiao 2024, RFS](https://ideas.repec.org/a/oup/rfinst/v37y2024i5p1409-1459..html)
- Null: 2012-2022 Wallstreetbets posts. Sentiment was significant in about 19% of models, with negative signs about three times as common as positive. [T, via page extraction] — [arXiv 2308.09485](https://ar5iv.labs.arxiv.org/html/2308.09485). A second study also found little to no signal outside names such as GME and AMC. [T, abstract] — [Wildi 2024 thesis](https://ora.ox.ac.uk/objects/uuid:6f3c53d3-f0d6-4232-b3cf-bf1696b200f9/files/dsf268587w)
- **In panics the sign may flip:** during the 2020 crash Robinhood investors acted as a small stabilising force. [K] — [Welch, "Retail Raw"](https://www.nber.org/papers/w27866.pdf)

### Inferences
- The free proxies for attention (volume spikes, large recent moves, maximum daily return) are the ones already tested in the project without gain. Reddit counts would mostly duplicate them.

### Gaps
- No study found that measures drawdowns of 30-50% after social-media attention over 1-6 months.

## 4. Institutional ownership, breadth, analysts

### Takeaway
Low institutional ownership matters mainly *together with* high short interest, where it marks stocks that are hard to short. On its own, and for analyst signals, the crash evidence is weak or second-hand.

### Cited Findings
- Low ownership combined with high short interest: -13% to -19% over the following year (Section 1). [T] — [Daniel, Klos, Rottke 2023](https://pure.uva.nl/ws/files/162685028/hhac075.pdf)
- Institutions increasingly sell or underweight high-fee stocks, so falling institutional ownership is partly a symptom of a high fee. [T] — [Daniel, Klos, Rottke 2025](https://pure.uva.nl/ws/files/276337956/ssrn-5673691.pdf)
- Type of holder matters: stable long-term institutions go with lower crash risk, short-term ("transient") ones with higher. [K] — [An, Zhang 2013, digest](https://rpc.cfainstitute.org/research/cfa-digest/2013/08/stock-price-synchronicity-crash-risk-and-institutional-investors-digest-summary)
- Conflicting evidence: stocks with high crash probability were overpriced *regardless* of institutional ownership. [K] — [Jang, Kang 2019](https://ideas.repec.org/a/eee/jfinec/v132y2019i1p222-247.html)
- Analyst forecasts are too slow: forecast errors and later revisions are predictable from the borrow fee, so analysts lag short sellers. [T, introduction] — [Daniel, Klos, Rottke 2025](https://pure.uva.nl/ws/files/276337956/ssrn-5673691.pdf)
- Earnings forecast dispersion goes with lower later returns, but two standard factor models make the effect insignificant. [K] — [dispersion study](https://acfr.aut.ac.nz/__data/assets/pdf_file/0016/105460/89269-What-drives-the-dispersion-anomaly.pdf)
- General caution: 64% of 447 published anomalies were insignificant once microcaps were handled properly. [K] — [Hou, Xue, Zhang](https://nber.org/papers/w23394)
- In a crash model with about 200 published predictors, two analyst-forecast variables ranked among the 20 most important, behind idiosyncratic volatility, bid-ask spread and maximum daily return. [T] — [Yang 2022](https://www.aeaweb.org/conference/2023/program/paper/r7H9itiF)

### Inferences
- The one untested and buildable combination is **short interest/shares outstanding × low institutional ownership**. Days-to-cover alone is not the same test.

### Gaps
- Ownership breadth: no usable source retrieved.
- No free historical source for analyst estimates was verified.

## 5. Crash and jackpot probability models

### Takeaway
Published models reach AUC around 0.76-0.78 for monthly falls of more than 20% across *all* stocks, mainly by separating volatile stocks from calm ones. This strategy buys only volatile stocks, so most of that advantage is unavailable to it.

### Cited Findings
- **OOS model, July 1996-Dec 2020, 204 predictors, price above $5.** Crash = monthly log return below -20%; base rate 5-6%. Mean AUC **0.759 (logit), 0.775 (machine learning)**. Flagging every stock above a 7% predicted probability catches 72% (logit) or 85% (machine learning) of crashes; the share of all stocks flagged was not found. The highest-risk decile had significantly negative alpha against the lowest. Job-market paper. [T] — [Yang 2022](https://www.aeaweb.org/conference/2023/program/paper/r7H9itiF)
- The most important predictors in that model were three versions of idiosyncratic volatility, then bid-ask spread, maximum daily return, forecast earnings, distance from the 52-week high, size and profitability. [T] — [Yang 2022](https://www.aeaweb.org/conference/2023/program/paper/r7H9itiF)
- High crash probability goes with abnormally low average returns; institutions that overweight such stocks nevertheless outperform, consistent with riding the bubble. [K] — [Jang, Kang 2019](https://ideas.repec.org/a/eee/jfinec/v132y2019i1p222-247.html)
- High "death" and high "jackpot" probability tend to occur in the same stocks. [K] — [Conrad, Kapadia, Xing 2014](https://ideas.repec.org/a/eee/jfinec/v113y2014i3p455-475.html)
- **Left-tail momentum, independent UK replication, 1996-2021:** the group with the worst past daily losses returned **-2.0% next month** against +0.5% for the safest (gap -2.5%, t = -3.8; risk-adjusted -1.8%, t = -4.0). The gap was still -1.49% per month in year 3. [T] — [Khasawneh et al. 2024](https://dspace.stir.ac.uk/retrieve/3035fc2a-e85a-4508-85bc-b209c8309560/1-s2.0-S1057521924002655-main.pdf)
- Original US result: the highest left-tail-risk decile averaged -0.31% next month (price of at least $5). [K] — [CXO summary of Atilgan et al.](https://www.cxoadvisory.com/equity-premium/underestimating-left-tail-persistence-among-individual-stocks/)

### Inferences
- The fall from AUC 0.76-0.78 (all stocks) to the project's 0.52 is what one would expect when the main predictor, volatility, is used as an entry filter and the target is a 126-day loss rather than a one-month fall. The horizon, definition and period also differ, so this is an explanation, not proof.
- A useful check of the project's own model: run it once on *all* NASDAQ stocks. An AUC well above 0.6 there would show that the code works and that the filter, not a bug, removes the signal.
- "Jackpot" and "crash" stocks overlap. Excluding predicted crashers will therefore also remove quick +10% hits.

### Gaps
- Realised crash frequency by predicted decile for Conrad-Kapadia-Xing and Jang-Kang: full texts not available; not found.

## 6. Market panics: which stocks rebound

### Takeaway
After panics the stocks that rebound hardest are past losers, distressed and highly leveraged firms, which are the same groups that look riskiest. Risk filters built on normal times therefore cost the most return on exactly the days this strategy buys.

### Cited Findings
- Momentum crashes happen in panic states, after market falls and with high volatility, when the market rebounds: past losers jump. They are partly predictable, and the pattern holds across periods, markets and asset classes. [K] — [Daniel, Moskowitz 2016, JFE](https://econpapers.repec.org/RePEc:eee:jfinec:v:122:y:2016:i:2:p:221-247)
- The distress anomaly (weak firms underperform) **does not hold in market downturns**. The leverage and beta of distressed stocks rise sharply, so a short position in them suffers large losses when the market turns. [K] — [Eisdorfer, Misirli 2020, Management Science](https://econpapers.repec.org/RePEc:inm:ormnsc:v:66:y:2020:i:6:p:2452-2473)
- High-fee (expensive to short) stocks also jumped in 2008/09 (Section 1). [T] — [Engelberg et al. 2020 draft](https://uncipc.org/wp-content/uploads/2021/05/The-Loan-Fee-Anomaly.pdf)
- **Counter-evidence, Covid:** financially flexible firms fell 9.7 percentage points (26%) less than inflexible ones within the same industry, and the gap *persisted* through the rebound. [K, abstract] — [Fahlenbrach, Rageth, Stulz 2021, RFS](https://pmc.ncbi.nlm.nih.gov/articles/PMC7798547). On the stimulus day, 24 March 2020, less flexible firms gained more. [K] — [Harvard Law School Forum summary](https://corpgov.law.harvard.edu/2021/04/01/how-valuable-is-financial-flexibility-when-revenue-stops-evidence-from-the-covid-19-crisis/)
- Forced selling reverses: after Lehman, stocks held by short-term institutions fell more and recovered more than those held by long-term ones. The same appears in October 1987. [K] — [Cella, Ellul, Giannetti 2013, RFS](https://econpapers.repec.org/RePEc:oup:rfinst:v:26:y:2013:i:7:p:1607-1648)
- The premium for buying recent losers rises with the VIX, including at industry level. [K] — [Nagel 2012](https://www.nber.org/papers/W17653)
- Within high-volatility/low-short-interest stocks, those with the *worst* prior-year return later did best (alpha 0.78%/month above the best prior performers). [T] — [Jordan, Riley 2014](https://business.gwu.edu/sites/g/files/zaxdzs5326/files/downloads/Finance_Seminar_Nov21_The-Long-and-Short-of-the-Vol-Anomaly.pdf)

### Inferences
- A distinction worth testing: a fall caused by **forced selling** (market- or industry-wide, large short-term holders) tends to reverse; a fall caused by **firm-specific news** or lack of cash tends not to. A simple free proxy is the share of the stock's recent fall explained by the market and its industry.
- The fundamental score's benefit (14.6% to 11.1% large losses) is consistent with the Covid evidence but at odds with the distress evidence. Its value on VIX-signal days should be judged separately from all days.
- The evidence rests on very few independent panics (1932, 2009, 2020). 2022 was a long decline without a quick rebound, so these results do not cover the strategy's worst period.

### Gaps
- No study found on single-stock crash frequency *conditional on* buying at high VIX.
- [Momentum Crashes, NBER version](https://www.nber.org/papers/w20439) refused access; loser-portfolio returns for 2009 not verified.

## 7. Free historical data and its limits

### Takeaway
Short interest, short volume, fails, 13F and fund-lending data are free. Borrow-fee history is not, and the free option archive misses nearly all of this strategy's losers.

### Cited Findings

| Signal | Free source | Limits |
|---|---|---|
| Short interest | FINRA files, twice monthly, exchange-listed and OTC ([FINRA](https://finra.org/finra-data/browse-catalog/equity-short-interest/files)) [K] | Already in the project from 2018. Needs shares outstanding (SEC filings) for the ratio |
| Daily short volume | FINRA daily and monthly files ([FINRA](https://www.finra.org/finra-data/browse-catalog/short-sale-volume-data)) [T] | The page shows the last 365 days; older data in files. A trading flow, not open positions |
| Failures to deliver | SEC, Feb 2004 to now, half-monthly ([SEC](https://www.sec.gov/data/foiadocsfailsdatahtm)) [K] | All securities only from 16 Sept 2008. Second half of a month appears around the 15th of the next. A balance, not new fails |
| Fund lending | SEC N-PORT data sets, Q4 2019 to now, quarterly ([SEC](https://www.sec.gov/data-research/sec-markets-data/form-n-port-data-sets)) [T] | Gives fund loans, not a market fee per stock. Too slow and indirect for a daily signal |
| Borrow fee, future | FINRA SLATE: start postponed to **28 Sept 2028** ([FINRA](https://www.finra.org/filing-reporting/slate)) [T] | No history before that |
| Borrow fee, today | Interactive Brokers public file with fee and shares available ([IBKR](https://www.interactivebrokers.com/support/faq/content/monitoring-stock-loan-availability-1163250499)) [K] | Current snapshot only. Usable as a live check, cannot be backtested |
| Option prices and implied volatility | DoltHub `post-no-preference/options`: table `volatility_history` runs 2019-02-09 to 2026-12-14; `option_chain` has bid, ask, implied volatility and Greeks ([query](https://www.dolthub.com/api/v1alpha1/post-no-preference/options/master?q=SELECT%20min(date)%2Cmax(date)%20FROM%20volatility_history)) [T] | Only 1,523-1,578 symbols per day on the four dates checked. One 2019 date returned nothing. The public query service often timed out |

**Coverage check on the project's own candidates** [own], volatility at least 80% and turnover at least $1M, currently listed stocks, symbols from the [DoltHub query service](https://www.dolthub.com/repositories/post-no-preference/options):

| Day (VIX) | Candidates | In DoltHub | Large losers (missed +10%, down over 30%) | Losers in DoltHub |
|---|---|---|---|---|
| 2020-03-20 (66) | 410 | 110 (27%) | 2 | 0 |
| 2022-06-17 (31) | 318 | 16 (5%) | 18 | 0 |
| 2025-04-04 (45) | 297 | 28 (9%) | 2 | 0 |

### Inferences
- Free option data cannot support a backtest for this universe: **none of the 22 large losers** on three panic days had data. Three days are a small sample, but the cause is structural: the archive covers about 1,500 mostly larger names.
- Because no free fee history exists, a fee filter could only be used live and unproven, or approximated with short interest ratio and low institutional ownership.
- Priority for any further test, best first:
  1. High short interest/shares outstanding **and** low institutional ownership (FINRA, SEC 13F). Only this combination is new, free and backed by a long sample. Expect a small effect.
  2. Share of the recent fall explained by market and industry (prices only).
  3. A live borrow-fee warning, for example above 10%/yr, shown as information and not as a tested rule.
- Not worth building: option skew, Reddit counts, abnormal daily short volume, failures to deliver, analyst dispersion.
- Any of these is a further test on 2021-2026 data that has already been used many times. Choose on 2018-2020 and check once.

### Gaps
- Free history of SEC 13F data sets and the exact start of the FINRA short-volume files were not verified here.
- Sites that promise historical borrow fees (for example iBorrowDesk) returned no readable content; their history and terms are unknown.
