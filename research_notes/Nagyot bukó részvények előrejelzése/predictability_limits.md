# Predictability limits of rare large single-stock losses, and which ML methods have credible evidence

Compiled 2026-12-15. How each source was read:

- **[FT]** = I read the relevant passages and tables in the extracted full text myself.
- **[FT-x]** = the full text was processed by an automated extraction tool. Numbers come from its output and were not checked line by line. Verify before quoting in a paper.
- **[ABS]** = abstract only. **[SNIP]** = search-result snippet or secondary summary only.
- **OOS** = out-of-sample, **IS** = in-sample.
- **[own calc]** = my arithmetic or simulation, not a published result.

"The project" is the user's system (facts from `irodalomkutatas.md` and the brief).

## 1. Benchmarks: what is the best published OOS performance for single-stock crash / drawdown / extreme-loss prediction?

### Takeaway
Published OOS AUCs run from about 0.56 to 0.78, and most of the spread comes from the event definition and the universe, not the algorithm. Fixed-threshold losses over all stocks score high (0.76-0.78) because volatility differs a lot across stocks. Volatility-scaled "crash" definitions score 0.55-0.62 (0.71 in one calm-market cell). I found no credible study with high accuracy inside an already high-volatility universe on panic days, which is the project's problem.

### Cited Findings

**Summary table (OOS unless noted)**

| Study | Event and horizon | Sample | OOS result | Read |
|---|---|---|---|---|
| [Yang 2022, job-market paper](http://www.aeaweb.org/conference/2023/program/paper/r7H9itiF) | Monthly log return < -20% (about 5% of stock-months), 1 month | US CRSP common stocks, price > $5, 1996-2020, 6-month rolling training, 294 test months | Mean monthly ROC-AUC 0.775 (EasyEnsemble/AdaBoost) vs 0.759 (logit); difference 0.016, significant at 1% | [FT] |
| [Kaya, Reichmann, Reichmann 2025, JBFA](https://www.econstor.eu/bitstream/10419/319309/1/JBFA_JBFA12831.pdf) | Firm-specific weekly return 3.09 SD below mean at any time in the next year (23% of firm-years) | 39,583 US firm-years, 3,563 firms, 1996-2018 | Logit 55.3%; boosting 56.3%; neural net 54.7%; random forest 53.4%; boosting with 10-K text 57.1% | [FT] |
| [Li, Wang 2026, arXiv](https://arxiv.org/pdf/2608.26115), 5-day target | 5-day return < -3.09 x trailing scaled volatility (base rate 0.5-0.7%) | 10,026 underlyings, 2015-2026, option features | XGBoost 0.706 (2015-19), 0.561 (2020-22), 0.665 (2023-26); logit 0.670 / 0.531 / 0.652 | [FT] |
| Same paper, 21-day target | Same rule at 21 days, yearly walk-forward | Same | XGBoost 0.586 / **0.615** / 0.623; logit/OLS 0.575 / 0.555 / 0.602 | [FT] |
| [Goldberg, Mouti 2019, arXiv](https://arxiv.org/html/1905.05237v2) | Realised maximum drawdown over the next 12 months (continuous) | Russell 3000, 1970-2019, test 2001-2019 | Kendall rank correlation 47.7% (XGBoost), 47.1% (OLS); for returns only 9.6% | [FT-x] |
| [Andreou, Han, Li 2025, J. Futures Markets](https://econpapers.repec.org/RePEc:wly:jfutmk:v:45:y:2025:i:10:p:1471-1490) | Extreme returns from option data, LightGBM | US, 1996-2022 | Crashes easier to predict than jumps; implied volatility and delta are strongest. No AUC in the abstract | [ABS] |
| [JBF 2026 extreme-return paper](https://www.sciencedirect.com/science/article/abs/pii/S0378426626001111) | Single-stock extremes | Not seen | Precision 0.59 according to `irodalomkutatas.md`. Publisher refused access (403), so **not verified here** | not read |
| [Alanis, Chava, Shah 2022, arXiv](https://arxiv.org/pdf/2212.12051) | Bankruptcy, 1 year ahead | US public firms, 2,585 bankruptcies, 1990-2019 | XGBoost AUC 0.92; 0.83 with the smaller predictor set. Filing text adds little | [FT, selected passages] |

- **Correction to an existing project note.** `irodalomkutatas.md` says option-based crash prediction is weakest in panic (0.561). That holds only for the 5-day target. On the 21-day target in the same paper, the high-volatility AUC (0.615) is higher than the calm one (0.586) — [Li, Wang 2026](https://arxiv.org/pdf/2608.26115) [FT].
- The same paper reports negative results. Next-month return R2 for XGBoost was -7.9% in the high-volatility regime and +1.3% in 2023-26, and that gain came mostly from one year (2025). Volatility was predictable: R2 of 0.20-0.41, with linear models as good as XGBoost — [Li, Wang 2026](https://arxiv.org/pdf/2608.26115) [FT].
- In Goldberg and Mouti, the top drawdown predictors were idiosyncratic volatility, realised volatility and beta. In 2008 the drawdown rank correlation fell to about 25% — [Goldberg, Mouti](https://arxiv.org/html/1905.05237v2) [FT-x].
- In bankruptcy prediction, the most important variables were excess return, idiosyncratic risk and relative size — [Alanis et al.](https://arxiv.org/pdf/2212.12051) [FT].
- Two tail signals on firm disclosures: a pilot on 24 technology firms gave t about -2.9 monthly, but the **pre-registered replication on 50 random S&P 500 firms failed** — [Zhang, Yang 2026](https://arxiv.org/pdf/2608.09089) [FT, abstract and selected passages].

**Likely bias problems, study by study**

- **Repeat crashers.** If the same firm's crashes sit in both training and test data, AUC is inflated: random forest +3.8 points, text logit +4.5 points, text SVM +6.2 points, boosting +1.5 points (rows matched by arithmetic because the extracted table was garbled) — [Kaya et al.](https://www.econstor.eu/bitstream/10419/319309/1/JBFA_JBFA12831.pdf) [FT].
- **Li and Wang:** they list as limitations that there is no CRSP merge and that the stock price comes from the option file. They test on the last 20% of days inside each regime for the 5-day target, so "high-volatility" is tested on the end of 2020-22 only, and training comes from the same regime — [Li, Wang](https://arxiv.org/pdf/2608.26115) [FT].
- **Yang:** the probability calibration splits each 6-month window at random, not by time. The price filter (> $5) removes many of the riskiest stocks — [Yang](http://www.aeaweb.org/conference/2023/program/paper/r7H9itiF) [FT].
- **Leakage can dwarf real signal.** In a controlled 2016-2024 test on S&P 500 and CSI 300 stocks, centred rolling features or same-day-open execution added roughly 19-23 Sharpe points for Ridge and LightGBM in the US. Global normalisation added only about 0.1 — ["When Alpha Disappears" 2026](https://arxiv.org/html/2605.23959v1) [FT-x].
- **Delisting.** Missing Nasdaq performance-related delisting returns are large and negative; the authors use -55% as the correction — [Shumway, Warther 1999](https://ideas.repec.org/a/bla/jfinan/v54y1999i6p2361-2379.html) [SNIP].

### Inferences
- **Precision stays low even for the best "firm-specific" model.** Kaya's boosting model catches 3.1 points more crashes than random in its top 10%, i.e. 13.1% of all crashes. With a 23% base rate this means about 30% precision in the riskiest decile [own calc].
- **Drawdown ranking is mostly volatility ranking.** A Kendall correlation of 0.477 means about 74% of random pairs are ordered correctly; 0.096 for returns means about 55% [own calc].
- **The project's volatility filter (80%+) removes the easiest signal.** I simulated stocks with fat-tailed daily returns over 126 days. A "big loser" never touches +10% and ends below -30% [own calc, details in section 2]:
  - All stocks (median volatility 45%): knowing only true volatility gives AUC of about 0.65-0.69.
  - Only stocks above 80% volatility: the same perfect knowledge gives about 0.50-0.57.
  - So the project's 0.51-0.53 is close to what volatility alone can deliver there. It is not evidence of a bad algorithm.
- Algorithm choice matters little: 0.016 AUC in Yang, 0.01 in Kaya, 0.6 points of rank correlation in Goldberg and Mouti.

### Gaps
- No study found with the project's exact target (missing +10% and losing 30-40% in 126 days) or tested only on panic-day entries.
- No credible 2023-2026 deep-learning or transformer study on US single-stock crashes with delisted firms included and AUC reported, despite a dedicated search. Other-market papers surfaced (Vietnam, Dhaka, Lithuania) but were not read.
- The JBF 2026 paper and the full text of Andreou et al. were not accessible.

## 2. Theory: how much single-stock risk is unpredictable?

### Takeaway
Volatility (how wide the outcomes are) is forecastable; direction (which side) barely is. Large single-stock moves arrive through jumps tied to news, so a model can say that a jump is likely but rarely that it will be bad. In my simulation, reaching AUC 0.60 in the project's universe needs directional skill far above what the literature supports.

### Cited Findings
- Identified firm-specific news explains 49.6% of overnight idiosyncratic volatility but only 12.4% during trading hours — [Boudoukh, Feldman, Kogan, Richardson 2019, RFS](https://ideas.repec.org/a/oup/rfinst/v32y2019i3p992-1033..html) [SNIP].
- Jump intensity and jump size are significantly related to news frequency and content; the link has strengthened over recent decades (21 million articles, over 9,000 firms) — [Jeon, McCurdy, Zhao 2022, JFE](https://ideas.repec.org/a/eee/jfinec/v145y2022i2p1-17.html) [SNIP].
- A typical stock earns its entire average annual return on the four days on which it jumps. A portfolio long high and short low predicted jump probability earned 9.4% a year, more where arbitrage is harder — [Kapadia, Zekhnini 2019, JFE](https://ideas.repec.org/a/eee/jfinec/v131y2019i3p666-692.html) [SNIP]. Predicted jump risk therefore goes with **higher** average return, so avoiding it has a cost.
- The opposite sign holds for crash probability: stocks with high predicted crash probability earn abnormally low returns, regardless of institutional ownership — [Jang, Kang 2019, JFE](https://econpapers.repec.org/RePEc:eee:jfinec:v:132:y:2019:i:1:p:222-247) [SNIP]. One SD more crash risk goes with about 50 bps lower monthly risk-adjusted return — [Yang](http://www.aeaweb.org/conference/2023/program/paper/r7H9itiF) [SNIP].
- Idiosyncratic volatility itself has a strong common factor across firms, although the residual returns are almost uncorrelated — [Herskovic, Kelly, Lustig, Van Nieuwerburgh 2016, JFE](https://www.nber.org/papers/w20076) [SNIP].
- Idiosyncratic, industry and market volatility all rose sharply in 2008-09 and COVID-19 — [Campbell, Lettau, Malkiel, Xu 2022](https://www.nber.org/papers/w29916) [SNIP].
- **Statistical limit.** When true mispricings are weak and rare, estimation error stops even optimal machine learning from exploiting them; a large gap separates the achievable and theoretical Sharpe ratio — [Da, Nagel, Xiu](https://bfi.uchicago.edu/working-papers/the-statistical-limit-of-arbitrage) [ABS].
- Forecasting the full monthly return distribution with neural networks gave only small gains. Average quantile loss for US stocks: GARCH 2.659, linear 2.592, best network 2.550 — [Baruník, Hronec, Tobek](https://arxiv.org/html/2408.07497v2) [FT-x].
- After market declines in high-volatility states, past losers behave like options, with high payoffs on a rebound — [Daniel, Moskowitz](https://www.nber.org/papers/w20439) [SNIP].

### Inferences
**Simulated ceiling in a volatility >= 80% universe [own calc].** "Directional skill" is the correlation between the forecast and the 126-day return; the scorer knows true volatility and that forecast perfectly.

| Directional skill | AUC, zero average drift | AUC, +60%/yr drift (base rate 12%, like the project) | Loser rate in riskiest 10% (base 12%) | Loser rate after dropping riskiest 30% (base 12%) |
|---|---|---|---|---|
| 0 | 0.50-0.51 | 0.55 | 16% | 11.1% |
| 0.1 | 0.52 | 0.55 | 15% | 11.2% |
| 0.2 | 0.55-0.57 | 0.58 | 18% | 10.9% |
| 0.3 | 0.59-0.60 | 0.62 | 22% | 10.0% |

- Reading: even unusually strong skill (0.3) cuts the loser rate only from about 12-13% to 10% by dropping 30% of candidates. **"Outstandingly accurate" loser detection is not a realistic target at this horizon in this universe.**
- Assumptions: Student-t (4 df) daily shocks, log-normal volatility spread, no market factor, no bankruptcy jump, no estimation error, forecast limited to volatility and mean. Simulation noise is about +/-0.01 AUC. A model that predicts skewness or distress directly could exceed these values, so treat them as a guide, not a theorem.
- Simulated average loss is larger than the project's (about -61% vs -40%), so the calibration is only approximate.
- The 2018-2020 AUC of 0.69 would need directional skill above 0.3 in this model. That points to selection luck or a one-off episode pattern rather than lasting skill.
- High-volatility losers on panic days also carry the rebound payoff. Filtering them out can remove winners, which fits the project's finding that avoidance barely raised net return.

### Gaps
- No published figure found for the maximum achievable AUC on single-stock crashes. The table above is my own estimate.
- Exact idiosyncratic share of variance for high-volatility Nasdaq stocks not found.

## 3. Regime shift: why did 0.69 become 0.52, and what helps?

### Takeaway
Four explanations fit: selection luck on few independent months, a special 2018-2020 pattern, real drift, and missing failed firms. Published remedies give modest gains. In general tabular benchmarks, specialised domain-adaptation methods usually do not beat ordinary training. Recency weighting and joint choice of window and model are the best-supported options.

### Cited Findings
- Longer training windows lower noise but import stale regimes, so model complexity and window length must be chosen together. A tournament method doing this reached OOS R2 of 0.049, a 14% gain on the best fixed window; monthly Sharpe 0.30 to 0.33. Advantage largest in the 1990 and 2001 recessions, small in 2008. **Data: 17 industry portfolios, not single stocks** — ["Nonstationarity-Complexity Tradeoff" 2025](https://arxiv.org/html/2512.23596) [FT-x].
- Temporal-shift benchmarks on tabular data:
  - Eight industrial datasets: gradient boosting and simple MLPs with embeddings were best; most newer techniques brought no benefit — [TabReD](https://arxiv.org/html/2406.19380v4) [SNIP].
  - 15 tasks: robustness methods shrink the shift gap but lose accuracy in-distribution; in- and out-of-distribution accuracy are strongly related (0.81) — [TableShift](https://arxiv.org/pdf/2312.07577) [SNIP].
  - On Wild-Time, none of 13 methods consistently beat standard training on the tabular dataset — cited in [Drift-Resilient TabPFN](https://arxiv.org/pdf/2411.10634) [SNIP].
- Finance papers on invariant or causal features report gains: [InvariantStock 2024](https://arxiv.org/pdf/2409.00671), [era-splitting trees](https://arxiv.org/html/2309.14496v3) [SNIP]. These are authors' own comparisons; I found no independent replication.
- Published predictors weaken: average long-short returns fell 26% out of sample and 58% after publication (97 predictors) — [McLean, Pontiff 2016](https://www.gwern.net/doc/economics/2016-mclean.pdf) [SNIP]. A larger later set shows 27% and 41% — [Published Return Predictors 2026](https://arxiv.org/pdf/2605.23905) [SNIP; attribution from a search summary, verify].
- The option smirk's link to next-month returns shrank steadily from 2015-19 to 2023-26 and became insignificant — [Li, Wang](https://arxiv.org/pdf/2608.26115) [FT].

### Inferences
- **Winner's curse.** The project compared about 20 set-ups (5 feature sets x 2 models x 2 targets). The best of 20 equally useless, independent models is expected to score 1.9 standard errors above average. With a realistic standard error of 0.02-0.04 AUC for three years, that is 0.04-0.07 [own calc]. It explains part of the drop of 0.17, not all.
- **Few episodes.** 2018-2020 panic entries are dominated by late 2018 and March 2020, both followed by sharp rebounds. 2021-2026 includes the long 2022 decline. A model trained on fast rebounds has not seen that outcome.
- **Common shocks dominate.** The project's own data show loser rates from 2% to 41% by entry month, and that entry month explains losing better (AUC 0.70 in hindsight) than any stock feature. Stock-level domain adaptation cannot fix a month-level shock.
- Separate models per regime would divide 66 months further. Pooled training with smooth recency weights, or one regime variable in a pooled model, is the safer design.
- Suggested low-cost test: expanding vs 3-, 5- and 8-year windows vs exponential weights, chosen only on past data, reported for all variants.

### Gaps
- No head-to-head study of pooled vs regime-specific models for single-stock crashes found.
- No credible evidence found that online learning fixes crash AUC at 6-month horizons. Labels arrive 126 days late, so online updates always lag.

## 4. Selective prediction, conformal methods, abstention and meta-labelling

### Takeaway
These methods can control an average error rate under stated assumptions, but they cannot create ranking skill. With AUC near 0.52, a guarantee on loser rate is met only by abstaining on nearly everything, or on whole periods. The binding constraint is the number of independent months, not the 83,000 cases.

### Cited Findings
- **What adaptive conformal inference guarantees:** long-run average miscoverage converges to the target for any data, with error at most (max(a1, 1-a1) + g)/(T g), where a1 is the starting level and g the step size. It guarantees nothing at an individual time, and the bound is loose early on — [Gibbs, Candès 2021](https://ar5iv.labs.arxiv.org/html/2106.00170) [FT-x].
- A later version adapts its step size to unknown shift — [Gibbs, Candès, JMLR 2024](https://www.jmlr.org/papers/v25/22-1218.html) [SNIP]. Weighted conformal methods lose less coverage under drift — [Barber et al.](https://arxiv.org/abs/2202.13415) [ABS].
- Exact distribution-free coverage conditional on the situation is impossible, so control within a regime is only approximate — stated in [Schmitt 2026](https://www.arxiv.org/pdf/2602.03903) [FT].
- **Best finance evidence (index and portfolios, not single stocks).** CRSP index 2018-2024, 99% VaR, target 1% breaches, historical-simulation base. Breach rate in the most volatile fifth of days: standard sliding window 3.14%, adaptive conformal 2.29%, time-weighted 1.14%, regime-weighted 0.86%. Simple time weighting is recommended as the default. Methods that react to errors widen only after a run of breaches — [Schmitt 2026](https://www.arxiv.org/pdf/2602.03903) [FT].
- Conformal risk control extends to non-exchangeable data by weighting relevant examples, for monotone losses — [Farinhas et al.](https://arxiv.org/abs/2310.01262) [ABS].
- Selective risk control on accepted cases:
  - SCoRE controls risk among trusted cases, assuming exchangeability, with extensions to shift. Uses: drug discovery, health, language models — [Bai, Jin 2026](https://arxiv.org/abs/2603.24704) [ABS].
  - A joint certificate for risk, acceptance rate and utility requires i.i.d. data and bounded losses; the authors call both "hard" assumptions — [Yu, Liu 2026](https://arxiv.org/pdf/2606.08517) [FT, selected passages].
- **Abstention in trading.** Geifman and El-Yaniv's rule on five metal futures (30-minute bars, 2011-2019) raised accuracy in every set-up, e.g. 53.7% to 56.5% at 38% coverage. After costs many strategies still lost money and the best Sharpe was 0.57 — [Trading via Selective Classification 2021](https://ar5iv.labs.arxiv.org/html/2110.14914) [FT-x].
- Avoiding stocks with uncertain forecasts: authors report better OOS portfolios and derive a "no participation" zone — [Liao, Ma, Neuhierl, Schilling 2025](https://arxiv.org/abs/2503.00549) [SNIP]. Uncertain stocks tend to be illiquid and hard to arbitrage; penalising uncertainty raised Sharpe from 2.98 to 3.44 — [Gaussian-process asset pricing](https://arxiv.org/pdf/2212.01048) [SNIP].
- FinAbstain (2026) links abstention to trading, but its trading tables are simulated, not empirical — [FinAbstain](https://arxiv.org/pdf/2607.24875) [SNIP].
- **Meta-labelling:** I found no rigorous independent OOS test. Evidence is a vendor's toy example ([Hudson & Thames](https://hudsonthames.org/meta-labeling-a-toy-example/)), synthetic data, and mixed practitioner reports, including one of worse performance ([QuantConnect](https://www.quantconnect.com/forum/discussion/14706/why-meta-labeling-is-not-a-silver-bullet/)) [SNIP].

### Inferences
**How much can be certified? [own calc]** Treat each month as one observation (loser share between 0 and 1) and use Hoeffding's bound at 90% confidence:

| Independent months | Added safety margin on loser rate | Best provable rate if zero losers were seen |
|---|---|---|
| 11 (66 months of entries, 6-month outcomes, no overlap) | +32 points | 19% |
| 66 (if months were independent) | +13 points | 3.4% |
| 300 | +6 points | 0.8% |

- The zero-loser column applies to one yes/no outcome per month. Sharper bounds (empirical Bernstein, betting-based) would help when month-to-month variance is low, but not by enough to certify "losers below 5%" with about 11-66 blocks at today's 12% level.
- A certificate that treats the 83,000 overlapping cases as independent is not valid. **The project's existing 42.6% / 95.5% certificate should be re-checked with months or episodes as the unit.**
- The price-target rule can work while loser filtering fails. "Will it touch +10%?" mostly depends on volatility and drift, which are forecastable; "will it collapse?" needs direction.
- Most promising use: control the **average portfolio loss per month** (bounded, monotone in exposure) by scaling exposure, not the identity of losers. That avoids needing stock-level skill.
- Meta-labelling is the same task as the project's loser model, so it inherits the same AUC ceiling.

### Gaps
- No paper found that uses conformal risk control to cap single-stock loser rates or drawdowns under shift in live or walk-forward trading. This is a real opening (section 8).

## 5. Predicting severity instead of occurrence

### Takeaway
This is the better-supported direction. Pooled models trained directly on tail losses clearly beat per-stock GARCH-type models. The gain of deep networks over a pooled linear model is only about 2%, and most skill is volatility. Expect better position sizing, not better loser picking.

### Cited Findings
- **Largest US single-stock tail study found.** Monthly 5% VaR and expected shortfall, over 40,000 US stocks, 153 characteristics, expanding window, OOS 2014-2023. Joint tail loss (lower is better) — [Zhang, Zhu, Zhu 2026, arXiv](https://arxiv.org/html/2606.04576) [FT-x]:

| Model | Loss |
|---|---|
| ReSGA (attention-type network) | 3.279 |
| LSTM | 3.306 |
| Plain neural net | 3.332 |
| Pooled linear | 3.344 |
| GAS (per stock) | 4.346 |
| GARCH (per stock) | 4.712 |

- In the same paper, 92.8% of stocks passed the VaR test and 82.9% the expected-shortfall test for the best model (linear: 70.1% for ES). More data helped more than more parameters. Transfer to other countries was uneven [FT-x].
- Quantile neural networks for monthly returns (US, OOS 1995-2018) beat GARCH on volatility error (4.63 vs 7.34). Gains were largest with micro-caps included and mostly insignificant in liquid stocks outside the US. Long-short returns from the 1% quantile were not significant — [Baruník et al.](https://arxiv.org/html/2408.07497v2) [FT-x].
- Extreme-value models with time-varying tails are competitive far in the tail, but the test was on crypto — [ECB WP 3166](https://www.ecb.europa.eu/pub/pdf/scpwps/ecb.wp3166~4e485ab256.sv.pdf) [SNIP].
- GARCH with an extreme-value tail gave acceptable VaR and ES for the S&P 500, IBM, Apple and Walmart — [Ruan thesis](https://thesis.eur.nl/pub/51657/Ruan.pdf) [SNIP].
- Drawdown severity over 12 months is rankable across stocks; OLS is nearly as good as XGBoost — [Goldberg, Mouti](https://arxiv.org/html/1905.05237v2) [FT-x].

### Inferences
- ReSGA beats the pooled linear model by 1.9% and GARCH by 30% [own calc]. The main lesson is **pool across stocks and use characteristics**; network architecture is secondary.
- For the project: fit the 10% quantile and expected shortfall of the 126-day return with pooled linear quantile regression and gradient boosting, and size positions inversely to predicted shortfall. The project's own test found volatility weighting barely helped, so the added value over plain volatility must be shown.
- Extreme-value fitting per stock is unsuitable at 126 days: each stock has only about two independent outcomes a year. It would have to be pooled.
- Score with proper tail losses (quantile loss, joint VaR-ES loss), not AUC. They use all observations and give more power than a 12% yes/no label.

### Gaps
- No 6-month-horizon expected-shortfall study on single stocks found; the evidence is for 1 day to 1 month.
- Quantile-specific (1%, 5%) loss tables in Baruník et al. could not be retrieved. ReSGA's treatment of delisted stocks was not visible.

## 6. Rare-event learning and validation

### Takeaway
A 12% event rate is not severe imbalance, so resampling is unlikely to help and harms calibrated probabilities. The real scarcity is independent time periods. Standard errors must be clustered by month or episode, and every tried variant must be counted.

### Cited Findings
- **Resampling.** Across 73 datasets, balancing did not improve strong classifiers, only weak ones — [To SMOTE or not to SMOTE](https://arxiv.org/pdf/2201.08528v3) [SNIP]. In clinical risk models, resampling gave no gain and worsened calibration — [arXiv 2603.00208](https://arxiv.org/pdf/2603.00208) [SNIP]. Counter-evidence: in five datasets SMOTE's calibration cost was small (+0.009) and undersampling was worse — [arXiv 2606.29720](https://arxiv.org/pdf/2606.29720) [SNIP].
- In stock crashes, up-weighting the rare class pushed XGBoost's Brier score to 0.18-0.20 vs 0.005-0.007 for logit, although ranking was better — [Li, Wang](https://arxiv.org/pdf/2608.26115) [FT]. Balanced ensembles gained 0.016 AUC in Yang, after recalibration — [Yang](http://www.aeaweb.org/conference/2023/program/paper/r7H9itiF) [FT].
- **Overlap.** Overlapping long-horizon returns add only marginal information, and usual corrections leave t-statistics greatly overstated — [Boudoukh, Israel, Richardson 2019, FAJ](https://rpc.cfainstitute.org/research/financial-analysts-journal/2018/0015198x-2018-1547056) [SNIP].
- **Clustered AUC.** The DeLong test assumes independent observations; a cluster-robust version exists — [clustered DeLong preprint](https://haben-michael.github.io/preprints/delong-cluster.pdf) [SNIP]. Resampling whole clusters is the standard bootstrap fix — [PMC10728486](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC10728486/) [SNIP].
- **Cross-validation.** One simulation-based comparison found combinatorial purged cross-validation had lower overfitting probability than walk-forward or ordinary k-fold — [SSRN 4778909, via mirror](https://www.scribd.com/document/725401650/SSRN-id4778909) [SNIP]. Walk-forward remains the realistic trading test — [arXiv 2512.12924](https://arxiv.org/pdf/2512.12924) [SNIP].
- **Multiple testing.** New return predictors should clear a t-statistic of about 3.0, not 2.0 — [Harvey, Liu, Zhu 2016](https://nber.org/papers/w20592) [SNIP].
- Once leakage was fixed in a political-science case study, complex ML was no better than logistic regression — [Kapoor, Narayanan 2023](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC10499856/) [SNIP].

### Inferences
- **Effective sample size [own calc].** 83,000 cases over 66 months is about 1,260 per month. With a within-month outcome correlation of just 0.05, the effective sample is about 1,300; with 0.01, about 6,100. Overlap between neighbouring months lowers this further. For anything that varies only by month, it is at most 66 and nearer 11.
- **Power [own calc].** Naive AUC standard error with 83,000 cases is about 0.003. If monthly AUC varies with SD 0.10-0.15, the smallest reliably detectable gain (80% power) is 0.034-0.052 with 66 independent months and 0.08-0.13 with 11. **An AUC of 0.52 cannot be told apart from 0.50 here, and improvements under about 0.03-0.05 cannot be proven.**
- Minimum protocol:
  1. Purge any training case whose 126-day outcome window overlaps the test period, and embargo at least 126 trading days.
  2. Compute AUC within day, average by month, and bootstrap blocks of at least 6 months.
  3. Pre-register one primary metric and one model; log all variants.
  4. Use class weights only if probabilities are recalibrated on later data.
- The 2021-2026 period has already been seen by earlier project development, so it is no longer a clean test set.

### Gaps
- No source found that settles inference with about 10-70 time clusters and overlapping labels for AUC. A simulation calibrated to the project's data would be needed.
- The primary paper on the deflated Sharpe ratio was not retrieved.

## 7. Time-series foundation models and LLMs

### Takeaway
There is no credible evidence that either predicts single-stock crashes. Off-the-shelf time-series models fail on returns and only match classical models on volatility. LLM back-tests inside the training period are contaminated by memory of what happened.

### Cited Findings
- **Returns.** Daily US stock returns, OOS 2001-2023, zero-shot: R2 of -1.37% (Chronos large) and -2.80% (TimesFM 500M), behind CatBoost and LightGBM. Models trained from scratch on financial data yearly did better and came close to or slightly above CatBoost on some measures; headline Sharpe ratios above 5 are before costs — [Rahimikia, Ni, Wang 2025](https://arxiv.org/html/2511.18578v1) [FT-x].
- **Pre-registered null.** 0 of 160 model-horizon-market combinations beat a no-change forecast on index futures. Apparent rank skill was reproduced by a trivial mean-reversion rule — [Upadhyay 2026](https://arxiv.org/abs/2611.12141) [ABS].
- **Volatility.** Nine zero-shot models on 50 assets showed no class-level advantage over econometric models. The smallest one edged Log-HAR narrowly, worth a few basis points a year before costs — [Brini 2026](https://arxiv.org/abs/2607.05291) [ABS].
- **Value-at-risk.** Fine-tuned TimesFM on 91 S&P 100 stocks (test 2015-2023, 1-day) was best or near best on calibration but only comparable to GAS on quantile loss. At 5% and 10% it failed to beat historical simulation at most significance levels. Zero-shot was not adequate — [Goel, Pasricha, Kanniainen](https://arxiv.org/html/2410.11773v7) [FT-x]. The sample uses constituents as of 2023 and does not discuss survivorship [FT-x].
- **LLM look-ahead bias.** Where a model "remembers" a firm-date, its forecast looks stronger: the effect adds about 32% of the headline signal's standalone strength for next-day returns and about 12% for capital spending. The interaction vanishes after the training cut-off, although some headline-based skill remains — [Gao, Jiang, Yan, v2 June 2026](https://arxiv.org/pdf/2512.23847) [FT].
- LLMs can recall broad index and stock moves — [Lopez-Lira, Tang, Zhu](https://arxiv.org/html/2504.14765v2) [SNIP]. Hiding firm names can lose more information than the bias costs — [arXiv 2603.26797](https://arxiv.org/pdf/2603.26797.pdf) [SNIP].
- Firm-level LLM crash work found was explanatory, not predictive (managerial evasion in Chinese Q&A, 2010-2024) — [PACIS 2026](https://aisel.aisnet.org/pacis2026/data_analtyics/data_anltics/11) [SNIP].

### Inferences
- Low priority for the project. The installed TimesFM could at most serve as one volatility input, compared against a simple HAR or EWMA benchmark.
- If an LLM is used to read filings (e.g. going-concern language), restrict it to extraction of facts in the text, and test it only on filings after its training cut-off, or use plain keyword rules.

### Gaps
- No study found that evaluates foundation models on single-stock 6-month tail loss.

## 8. What would count as a publishable contribution?

### Takeaway
Not "we predict crashes accurately". A credible paper would show how predictable these losses are, how much of that is just volatility, why apparent skill disappears, and what can still be guaranteed at portfolio level. Negative results have publishable precedents if the design is pre-specified and the data include delisted firms.

### Cited Findings
- Precedents for well-designed null or boundary results: a [pre-registered evaluation with 0 of 160 wins](https://arxiv.org/abs/2611.12141) [ABS]; a [failed pre-registered replication used to define a signal's scope](https://arxiv.org/pdf/2608.09089) [FT]; a [leakage benchmark](https://arxiv.org/html/2605.23959v1) [FT-x]. All three are preprints, so this shows feasibility, not journal acceptance.
- A crash paper with a top AUC of only 57% was published in a peer-reviewed journal; it stresses OOS design and tests the repeat-crasher bias — [Kaya et al., JBFA 2025](https://www.econstor.eu/bitstream/10419/319309/1/JBFA_JBFA12831.pdf) [FT].
- A paper combining time- and regime-weighted conformal control with honest coverage bounds covers only indices and portfolios — [Schmitt 2026](https://www.arxiv.org/pdf/2602.03903) [FT].

### Inferences
Candidate contributions, strongest first (my judgement):

1. **Predictability ceiling, split by source.** Show that crash AUC falls from the 0.7s to near 0.5 as the universe is restricted by volatility, and separate volatility, direction and month effects. This would reconcile the conflicting literature (0.56 vs 0.78). Novel as far as this search shows.
2. **Episode-level risk certificate.** Selective or conformal risk control with the month or episode as the unit, and a statement of how many episodes a given guarantee needs. No finance paper found does this for single-stock losses.
3. **Severity-based exposure control.** Pooled expected-shortfall forecasts at 126 days feeding conformal position sizing, judged on portfolio tail loss against a plain volatility-scaling benchmark.
4. **Why crash models fail out of sample.** Decompose the 0.69 to 0.52 drop into selection luck, episode mix, drift and survivorship.

What reviewers would require:

- **Survivorship-free data.** The project holds only currently listed firms. This is the largest single obstacle: the worst outcomes are missing. CRSP, or an equivalent with delisted stocks and delisting returns, is needed.
- A longer sample with more panic episodes (1990s onward), since 66 months cannot support strong claims.
- A fresh test period or pre-registered forward test, because 2021-2026 has been used.
- Benchmarks: volatility alone, logit on distress variables, and "skip the whole month".
- Results by month with clustered intervals, and all variants reported.

Practical priorities for the system itself:

1. Control timing and exposure (month-level risk) before stock picking.
2. Keep the fundamental score as a group filter. It cut big losers from 14.6% to 11.1%, more than any model here.
3. Spread entries across months, which the project's own test showed cuts the worst 5% outcome from -13% (20 stocks, one day) to -6% (20 stocks, 10 months).
4. Stop searching for a better classifier on the same price and fundamental features. Only new information (option prices, borrow cost, going-concern text) has a plausible route to more skill, and even option data gave only about 0.62 at one month.

### Gaps
- Novelty claims rest on this search, not a systematic review. Check SSRN and Google Scholar before submission.
- I did not look up specific journals' policies on pre-registered or null results.
- Option-implied and borrow-cost data were not tested by the project, so their value in the 80%+ volatility universe is unknown.
