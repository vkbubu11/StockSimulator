# Filing, accounting and text signals that precede large individual stock losses (1-12 months)

Compiled 2026-12-15. Adds to `irodalomkutatas.md`; items already there (Campbell et al., Kaya et al. 57% AUC, Bartov-Konchitchki, Guragai) are not repeated.

**Evidence tags**
- [F] = I read the relevant sections and tables in the paper's own text (usually a working-paper version).
- [P] = web page or open-access article read through a fetch tool that extracted the numbers. Not checked line by line.
- [A] = abstract, snippet or secondary summary only. Verify before quoting.
- IS = in-sample or descriptive historical sort. OOS = model fitted earlier, tested later. Event-study means are IS by nature.

**Three points for the report writer**
1. Almost every paper reports *average abnormal returns* over 12 months or more. Very few report the *share of stocks losing 30-50%*. The few that do are marked **[tail]**.
2. Nearly all strong samples end before 2015. Post-2015 evidence is thin, and where it exists it is usually weaker.
3. Skewness matters. Distressed stocks have a bad median but a few huge winners. A +10% limit sell cuts off those winners, so medians and loss shares fit this strategy better than means.

## Going-concern opinions and auditor signals: size, timing, extraction

### Takeaway
Going concern (GC) is the best-documented filing flag for the worst outcomes. The drift is about -14% to -19% over 12 months, concentrated in lottery-like stocks, and 44% of flagged firms went bankrupt or delisted within a year in 1993-2007. I found no post-2015 return estimate, and flagged firms were much smaller than this system's liquid universe.

### Cited Findings
- Kausar, Taffler, Tan (2009, JAR): downward drift of about -14% over the year after a first-time GC opinion. [A] — [EconPapers](https://econpapers.repec.org/RePEc:bla:joares:v:47:y:2009:i:1:p:213-239)
- The 2013 working-paper version of Kausar, Kumar, Taffler covers 1,214 first-time GC firms, 1993-2007 (NYSE/AMEX/NASDAQ, no financials or utilities). Abnormal return against size/book-to-market matched firms, from day +2: **-13% at 6 months, -19% at 12 months**. [F, IS] — [EFMA 2013 paper](https://www.efmaefm.org/0EFMAMEETINGS/EFMA%20ANNUAL%20MEETINGS/2013-Reading/papers/EFMA2013_0513_fullpaper.pdf)
  - **[tail]** 44% entered bankruptcy or delisted in the following year.
  - Firms were tiny: mean market cap $53m, mean ROA -46%, only 29% had analyst coverage.
  - 64% already met the "lottery stock" definition (low price, high idiosyncratic volatility and skewness) two days before the GC date, rising to 75% in the year after, against 23% of all CRSP stocks.
  - The drift by trader type and the announcement reaction use 1993-2003 only (1,047 firms). The drift sat where small traders were net buyers on the news: -21% (6 months) and -28% (12 months). Where they were net sellers: +1% and -2%, not significant.
  - Announcement reaction was about -5% mean, -3% median.
- Published 2025 version (J. Financial Markets): the anomaly is concentrated in lottery-like firms, -17% to -32% over the next year. The manuscript is access-restricted. [A] — [Warwick repository](https://wrap.warwick.ac.uk/192201)
- **Negative result on the immediate reaction.** Myers, Shipman, Swanquist, Whited (2018, RAST): most GC modifications arrive together with the earnings announcement. The incremental price reaction to the GC itself is statistically weak and much smaller than earlier work implied. [A] — [IDEAS](https://ideas.repec.org/a/spr/reaccs/v23y2018i4d10.1007_s11142-018-9459-x.html)
- After ASU 2014-15 (management must assess GC itself), one study finds the market reacts more negatively to substantial doubt and that management's conclusions are *more* indicative of corporate failure. Credible mitigation plans soften the reaction. This is the only post-2015 support found, and it concerns failure and announcement reaction, not later drift. [F for the letter, A for the study] — [Center for Audit Quality letter](https://www.iaasb.org/sites/default/files/2023-08/caq_iaasb_going%20concern_2023-08.pdf)
- Mayew, Sethuraman, Venkatachalam (2015, TAR), bankruptcies 1995-2012: MD&A text (management's GC statement plus tone) predicts bankruptcy beyond ratios, market variables and the auditor's opinion, up to three years ahead. [A] — [Duke](https://scholars.duke.edu/publication/1096688)
  - Predictive accuracy of text alone: 85% one year ahead (ratios alone 90%); three years ahead 73% (ratios 66%). Target is bankruptcy, not price. [A] — [Harvard Law Forum](https://corpgov.law.harvard.edu/2013/08/22/mda-disclosure-and-the-firms-ability-to-continue-as-a-going-concern/)
- GC disclosure is described by an audit firm as common in biotech and "not overly unusual". Opinion, not data. [A] — [RSM](https://www.rsmus.com/insights/services/audit/biotech-financing-structures-and-accounting-implications)
- Extraction: real filings carry XBRL items labelled "Substantial Doubt about Going Concern, within One Year". — [example filing](https://sec.gov/Archives/edgar/data/1385818/000155837023019015/R44.htm)

### Inferences
- The flag fits "avoid the worst" better than "rank everyone". In this universe (at least $1M daily turnover) it will fire mostly on cash-burning biotech and small tech, and will overlap with the existing cash-burn and cash-flow/assets inputs. Test the *increment* over the current score, not the raw effect.
- The main benefit may be invisible in the current backtest. GC firms often delist, and the project holds only currently listed companies, so a GC test there will understate the effect.
- Extraction recipe (my suggestion, not from a paper): in the 10-K or 10-Q main document, match `substantial doubt` within about 200 characters of `going concern`, and reject sentences with negation or "alleviated", or generic risk-factor wording ("may", "could"). Keep three states: none / doubt raised but alleviated / doubt exists. Date by the filing date. First-time flags are the documented case.
- 10-Q text matters as well: an annual-only flag can be up to 12 months stale on a panic day.

### Gaps
- No post-2015 estimate of 3-12 month returns after GC found.
- No source gives the share of GC stocks losing 30-50% within 6 months.
- Menon and Williams (2010) was not retrieved directly; it appears only as cited inside the EFMA paper. No usable auditor-change or auditor-size evidence was found.

## 10-K/10-Q text change and tone

### Takeaway
"Lazy Prices" is strong in 1995-2014 but is an average-return effect of roughly 0.3-0.6% a month, not a crash detector. Informal post-2014 replications are mixed to weak. The one study linking text change directly to crash risk finds a very small effect.

### Cited Findings
- Cohen, Malloy, Nguyen (2020, JF), US 10-K/10-Q 1995-2014, quintile sorts held 3 months. [F, IS] — [accepted version, Harvard DASH](https://dash.harvard.edu/server/api/core/bitstreams/837f965d-78fd-4f8e-8f8e-78622de15a26/content)
  - Equal-weighted 5-factor spread, non-changers minus changers: 0.27% to 0.45% a month. Value-weighted: 0.34% to 0.58%.
  - **The part a long-only avoider could use is small:** the biggest changers' own equal-weighted 5-factor alpha is only -0.06% to -0.15% a month. Much of the equal-weighted spread comes from non-changers doing well.
  - Risk Factors section changes: up to 1.88% a month (t = 2.76), the largest cut among many tested. The authors call the section results "suggestive but not definitive".
  - The effect is *not* stronger in small firms; changers average $3.5B market cap against $2.5B. That is the opposite of what this universe needs.
  - Lower similarity also predicts more 8-Ks, negative earnings surprises, higher short interest and more bankruptcies ("suggestive evidence").
- **[tail]** "Textual Changes in 10-Ks and Stock Price Crash Risk" (working paper, May 2023; 31,195 firm-years, 1994-2018, Doc2Vec): significant at 1%, but one standard deviation more similarity lowers next-year crash risk by only **1.8% of a standard deviation**. In-sample regression, no OOS test seen. [F, IS] — [AFA-hosted PDF](https://afajof.org/management/viewp.php?n=56560)
- Informal replications, not peer reviewed, mostly large caps, so weak evidence either way. All [A]:
  - A replication package for a semantic-similarity study states that the effects fade after 2015, vanish during COVID and recover from 2022. — [OSF](https://osf.io/v9h56/overview) (seen only in a search summary; the page itself returned no text)
  - S&P 500, 9,553 10-Ks, 2005-2026: full-document similarity not significant (t about -1.19), Risk Factors borderline (t about 2.08). The search summary did not attribute these figures to one specific repository; likely candidates are [this one](https://github.com/alezcano02/10k-risk-factors-lazy-prices) and [this one](https://github.com/Shardul-Pandit/Lazy-Prices). Do not quote without checking.
  - S&P 100 replication with a deflated Sharpe ratio. — [GitHub](https://github.com/iqueipopg/lazy-prices)
- FinBERT-XRC (arXiv 2024) uses 10-K text to predict post-filing *volatility*, not direction or crashes. [A] — [arXiv 2405.01881](https://arxiv.org/abs/2405.01881v3)
- A 2026 preprint finds that *structured* distress language in 10-K narratives adds bankruptcy information beyond ratios, and that a broad tone measure cannot separate the source of strain. [A] — [arXiv 2606.05623](https://arxiv.org/html/2606.05623)

### Inferences
- Low priority for this system. Even at the original strength, avoiding changers would add well under 1% per 6-month trade.
- Specific phrases (substantial doubt, covenant breach, insufficient cash for 12 months, material weakness) look more promising than general similarity or tone. This rests on the bankruptcy literature, not on price-crash evidence.
- The text models already cited in `irodalomkutatas.md` (57% AUC with numbers plus text) agree: text adds little for price crashes.

### Gaps
- No peer-reviewed OOS replication of Lazy Prices after 2014 for small volatile stocks found.
- No LLM-based study found that reports AUC for individual losses of 30-50%.

## Dilution and financing: ATMs, registered directs, toxic converts, warrants, cash runway

### Takeaway
This is the strongest group with a post-2008 sample. Registered directs and confidentially marketed offerings (2008-2021) are followed by about -14% versus the market in year 1 and -29% in two years, worse with warrants. Floating-price converts are the worst documented case (85% negative after a year), but that sample is 1990s. For ATMs I found no long-run return study.

### Cited Findings
- Huang and Qian (2024 working paper), 2,589 offerings, 2008-2021: 1,170 registered directs (RDO) and 1,419 confidentially marketed offerings (CMPO). [F, IS; spans post-2015] — [Kennesaw State](https://www.kennesaw.edu/coles/research/docs/fall-2024/fall-24-04.pdf)
  - Market-adjusted buy-and-hold, 1/2/3 years: **RDO -16.4% / -33.1% / -42.4%; CMPO -12.6% / -25.8% / -31.7%**.
  - Style-matched, 1 year: RDO -22.8%, CMPO -12.6%.
  - Raw 1-year mean is only -1.4%, so most of the shortfall is versus a rising market.
  - **Warrants attached (733 deals) are worse:** 2-year market-adjusted -41.8% vs -24.1%. 1-year -20.0% vs -12.1%.
  - Hedge funds as the only named buyers: 1-year -14.5%, 3-year -57.3%. With corporate, VC or private-equity buyers: +3.0% and -12.4%.
  - Not a micro-cap artefact: excluding issuers of $75M or less, 3-year returns are still -33.9% (RDO) and -27.9% (CMPO).
  - Monthly market-model alpha is about -1.0% in the first 12 months (value-weighted, regressions July 2009 to November 2022).
- PIPEs (Lim, Schwert, Weisbach): issuers are mostly small (93% below $1B), and the authors say issuers' long-run performance tends to be poor. Investors who got the discount and warrants averaged +12.1% abnormal but a median of 1.7%. [A] — [Harvard Law Forum summary](https://corpgov.law.harvard.edu/2017/11/16/the-economics-of-pipes), [NBER w23967](https://www.nber.org/papers/w23967)
- **[tail]** Hillion and Vermaelen, "Death spiral convertibles" (JFE 2004; read in the May 2001 version): 487 floating-price issues by 277 firms before August 1998. [F, IS, old] — [working paper](https://www.ou.edu/dam/price/Finance/CFS/paper/pdf/Vermaelen.pdf)
  - Mean one-year loss for common holders **-34%; 85% of one-year returns negative**.
  - 41% of issuers (116 of 277) were delisted or in serious trouble by the end of 1999.
  - The size of the conversion discount is the best predictor of poor performance. Firms were small (median market cap $43M).
- ATMs (Billett, Floros, Garfinkel, JFQA 2019): users are smaller, more opaque, less profitable, R&D-heavy. By 2016 ATM incidence was 63% of SEO incidence. No long-run return result in the text I searched. [F for the search, A for the figures] — [paper](https://www.biz.uiowa.edu/faculty/jgarfinkel/pubs/ATM.pdf), [IDEAS](https://ideas.repec.org/a/cup/jfinqa/v54y2019i03p1263-1283_00.html)
- Cash runway: without the proceeds, 62.6% of SEO issuers would run short of cash by the following year (DeAngelo, DeAngelo, Stulz). Low runway therefore predicts *dilution*. The paper is not about later crashes. [A] — [NBER w13285](https://www.nber.org/papers/w13285)

### Inferences
- **Conflict with the project's own data.** The project already tested 424B offerings (6 months), S-1/S-3 (12 months), 8-K 3.02 and reverse splits. The combined rule was not significant in 2021-2026. The literature suggests the form type alone is too coarse. Terms carry the signal: warrants or pre-funded warrants attached, buyer type, and discount.
- Most of the documented underperformance builds over 1-3 years. Over this system's 126 days or less, the 1-year RDO figure implies a mean drag of very roughly 5-8%, spread over many stocks.
- Useful refinement: parse 424B5 and 8-K 1.01/3.02 text for `warrant`, `pre-funded`, `registered direct`, `variable rate`, `equity line`, `alternate conversion price`, and scale offering size by market cap.
- Runway = (cash + short-term investments) / quarterly operating burn, from XBRL already downloaded. It overlaps with the existing cash-burn input.

### Gaps
- No ATM-specific 3-12 month return evidence, and no post-2015 study of variable-rate converts or equity lines.
- Huang and Qian report means, not medians or the share losing more than 30%.

## Earnings quality and manipulation scores

### Takeaway
Manipulation scores predicted average returns well before 2002 and weakly after. Machine-learning fraud detection has not been shown to predict price crashes, and its headline gain over a simple logit on the top-1% metric disappeared after a code correction. The most relevant accounting work, a score built for declines of 50% or more, exists but I could not verify its results.

### Cited Findings
- Beneish, Lee, Nichols (2013, FAJ), 1993-2010, model fixed with pre-1993 data, so true OOS. [F, OOS] — [paper](https://bpb-us-w2.wpmucdn.com/sites.udel.edu/dist/a/855/files/2020/07/Earnings-Manipulation-and-Expected-Returns.pdf)
  - Flagged firms (M > -1.78, 17.4% of firm-years): size-adjusted 12-month return -7.5%, against +2.4% for the rest.
  - **Strong decay in their own table: spread -14.6 points in 1993-2001, only -2.7 points in 2002-2010** (flagged firms averaged +0.5% in the later half).
  - Biggest cut: the lowest-accrual quintile, 19.8 points between low and high M-score.
  - The model flagged 71% of the famous fraud cases in advance.
- Bao et al. (2020, JAR) fraud model. Corrected OOS AUC 0.723 (originally 0.725), still 7.7% above the Dechow logit. But the top-1% metric (NDCG) fell from 0.049 to 0.024, which is **13% worse than the Dechow logit instead of 75% better**. Test period 2003-2008, with 10 vs 8 frauds caught. Gow argues some form of retraction is appropriate. [P] — [Gow's note](https://iangow.github.io/notes/published/bklyz.html), critique: [Walker 2021](https://econjwatch.org/file_download/1185/WalkerMar2021.pdf)
- Dechow F-score: an MIT thesis (2004-2012 data) reports generally negative risk-adjusted returns for M-score flags, and only some industry-level underperformance for F-score flags. [A] — [MIT DSpace](https://dspace.mit.edu/handle/1721.1/90228)
- **[tail]** Ak, Rossi, Sloan, Tracy, "Navigating Stock Price Crashes" (2015 draft), 59,489 six-month observations, July 2001 to June 2014, market cap of at least $100M. [F, IS] — [draft PDF](https://optionsamurai.com/api/media/file/SSRN-id25858111.pdf)
  - Five flags (top quintile): abnormal turnover, **3-year absolute accruals (opacity)**, short interest, expected sales growth, low book-to-market.
  - Next 6 months, 0 to 5 flags: mean worst single day -6.7% rising to -14.4%; active return **+1.15% falling to -6.00%**, monotonic from 0 to 5.
  - Avoiding stocks with 3 or more flags removes about 10% of the universe. Equal-weighted active return is +4.4% a year for the kept group and **-10.4% for the avoided group**. The effect is much stronger equal-weighted, meaning in smaller stocks.
  - Short interest is the best single predictor. Explanatory power for standardised crashes is only 4.2%. The authors call it "far from perfect foresight".
  - Opacity and book-to-market stop working when the target is left-tail skew only: they predict big moves in *both* directions.
- **[tail]** Ak (2016, Berkeley dissertation), "Predicting Extreme Negative Stock Returns: The Trouble Score": uses accounting data to predict **price falls of 50% or more**, with out-of-sample score tables and returns by score decile. Closest match to the user's question. Results not verified. [A] — [eScholarship record](https://escholarship.org/uc/item/96n8k6ks)
- **[tail]** Safdar, Neel, Odusami (2022, RQFA): financial-statement information is linked to left-tail risk (a search summary gives the crash definition as a one-year return of -50% or worse). Put options price it, the stock market reacts late. Magnitudes not seen. [A] — [IDEAS](https://ideas.repec.org/a/kap/rqfnac/v58y2022i4d10.1007_s11156-021-01036-6.html)

### Inferences
- **Best new candidate from this group: the flag count from Ak, Rossi, Sloan, Tracy.** It targets a 6-month horizon, works better in smaller stocks, and gives a simple "avoid the worst 10%" rule. Four of the five inputs are available free. Expected sales growth needs analyst data; trailing growth is an untested substitute.
- The universe here already has 80%+ volatility, so part of the spread (which partly sorts on volatility) will be absorbed. Opacity may also cost winners that reach +10%, since it predicts jumps both ways.
- M-score and fraud models: low priority. The target event is rare and the post-2001 return effect is small.

### Gaps
- Full results of the Trouble Score. The site refused a scripted download (403). A later fetch with another tool returned the PDF, but I left it unread because the instructions were not to work around a refusal. The user can open the eScholarship record directly; it is worth reading first.
- No OOS test of the five-flag rule after June 2014 found.

## Known binary events: trials, FDA decisions, earnings, lock-ups, reverse splits

### Takeaway
Earnings are the dominant trigger of single-day crashes (about 68-78%). Trial failures sit inside a 9% "other announcement" group across all stocks, though their share is surely higher in biotech. Reverse splits are the only event found with large, recent, tail-style numbers: 43% of stocks lost at least half in 12 months.

### Cited Findings
- **[tail]** Causes of 686 crashes, July 2012 to June 2014 (hand-collected, market cap of at least $100M): **earnings 67.9%, pre-announcements 9.9%, other firm announcements 9.3% (mostly failed trials), regulatory rulings including FDA 2.3%, legal 1.6%**. The earnings-related share rose from about 20% in 2001 to almost 70% in 2014. [F] — [Ak et al. 2015](https://optionsamurai.com/api/media/file/SSRN-id25858111.pdf)
- Trial outcomes, 13,807 trials, 379 US-listed sponsors, 2000-2020 (Singh et al., PLOS ONE 2022). [P] — [PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC9439234/)
  - Mean day-0 abnormal return is small: endpoints not met -2.0%, lack of efficacy -1.7%. The sample is dominated by large sponsors.
  - **The tail is extreme:** worst single events -80% (safety), -90% (lack of efficacy), about -100% (endpoints missed). Best +485%.
  - Early-stage biotechs react far more than big pharma, the largest effect in the study.
  - Nothing significant the day before, so no warning in price. Failed trials drift down for two more weeks (size not given in the text).
- IQVIA (industry white paper): average value loss on negative results of 7% (phase 1), 16% (phase 2), 22% (phase 3). [A] — [IQVIA](https://iqvia.com/-/media/iqvia/pdfs/library/white-papers/how-clinical-trial-results-impact-biopharma-valuations.pdf)
- FDA rejection (complete response letter): only single cases found, such as Replimune -77% intraday in 2025, and at least one stock that rose. No usable average. [A] — [RTTNews](https://www.rttnews.com/3662437/fda-complete-response-letter-crl-explained-what-it-means-for-biotech-stocks.aspx), [FiercePharma](https://www.fiercepharma.com/pharma/fda-rejections-aquestives-shares-go-while-pharmings-go-down)
- **[tail]** Reverse splits, 1,064 US cases, 2012 to November 2026 (Quotelinks, vendor data study, not peer reviewed). [P, IS; mostly post-2015] — [study](https://quotelinks.com/research/reverse-stock-splits.html)
  - After 12 months: **median -39%, mean -5%, 71% fell, 43% lost at least half**. After 24 months: median -53%, and 23% had stopped trading.
  - Only 25% beat size peers. Median 12-month return by ratio: below 1:10 -17%, 1:10-1:19 -41%, **1:20 or more -60%**.
  - 42% were healthcare. 454 splits in 2023-2025 against 85 in 2013-2015.
- Peer-reviewed reverse-split evidence is older and mostly agrees: -10.8% (1 year) and -33.9% (3 years) in Desai and Jain (1997). [A] — [SSRN](https://papers.ssrn.com/ab_id=8448)
  - Contrary: a 24-market study (1990-2016) finds underperformance overall, *with microcaps as the exception*. [A] — [IDEAS](https://ideas.repec.org/a/eee/riibaf/v47y2019icp552-562.html)
- Lock-up expiry: student theses on US samples (one with 2,428 issuers, 2003-2022) find significantly negative abnormal returns around expiry, stronger for VC-backed issuers and at high VIX. No reliable effect size found. [A] — [Erasmus thesis](https://thesis.eur.nl/pub/67687/572140.pdf) (one of several theses in the results; check which holds which sample)

### Inferences
- With a holding period of up to 126 days, every position crosses one or two earnings dates, so "avoid earnings" cannot work as an entry filter. It could only limit size or prefer entries just after a report. The project already has a days-since-earnings variable.
- Avoiding known trial readouts removes both tails. With a +10% limit sell the upside tail is capped while the downside is not, so the asymmetry argues for avoidance on paper. **I found no study showing that avoidance improves results.**
- Reverse splits overlap with low price and prior losses (the median stock had already fallen 72%). The ratio (1:20 or more) is a cheap refinement of the project's existing 3-year reverse-split flag.

### Gaps
- No study found on the share of 30-50% losses over 3-6 months (as opposed to one-day crashes) explained by binary events.
- No event study found for FDA decisions restricted to small biotech.

## Which signals can be built from free data

### Takeaway
All main candidates except analyst growth forecasts and stock-loan fees can be built free from EDGAR, FINRA and ClinicalTrials.gov. The real limit is survivorship: a test on today's listed names misses most of the worst cases.

### Cited Findings
- EDGAR APIs (submissions, companyconcept, companyfacts, frames) are free without a key. Nightly bulk files: `companyfacts.zip`, `submissions.zip`. [P] — [SEC](https://www.sec.gov/search-filings/edgar-application-programming-interfaces)
- Request limit: 10 per second. [A] — [SEC](https://www.sec.gov/os/accessing-edgar-data)
- EDGAR full-text search covers filings and exhibits since 2001. Supports exact phrases, NEAR(n), form-type and date filters. Results are ranked by relevance, not exhaustive. [P] — [SEC FAQ](https://www.sec.gov/edgar/search/efts-faq.html)
- FINRA short-interest archives go back to 2014, and FINRA's page says that before June 2021 they cover OTC securities only. [A] The project's own download contradicts this (see Inferences). — [FINRA](https://finra.org/finra-data/browse-catalog/equity-short-interest/files)
- FDA has published complete response letters since July 2025, available through openFDA. They are redacted, and sources conflict on coverage (2020-2024 vs. more). [A] — [openFDA](https://open.fda.gov/apis/transparency/completeresponseletters)
- ClinicalTrials.gov gives the primary completion date, which is the last data-collection visit, *not* the readout date. [A] — [University of Colorado guide](https://research.cuanschutz.edu/crs/clinical-research-support/clinical-research-administration/clinicaltrials.gov-support/tips-of-the-week-archive/tip-of-the-week-april-2-2020/tip-of-the-week---primary-completion-dates-and-study-completion-dates)
  - Many dates are estimates and can change. [A] — [Market Chameleon](https://marketchameleon.com/Learn/biotech-catalysts)

### Inferences
Ranking is my judgement from the evidence above. "Effort" assumes the project's existing SEC and FINRA downloads.

| Priority | Signal | Free source | Evidence for large losses | After 2015? | Effort |
|---|---|---|---|---|---|
| 1 | Going-concern doubt (exists / alleviated / none) in latest 10-K or 10-Q | EDGAR filing text, partly XBRL | Strong, old | Failure link only | Medium (text download) |
| 2 | Flag count: turnover jump, 3-year absolute accruals, short interest, growth, low B/M | XBRL, FINRA, prices | Good, 6-month horizon | Not tested | Low |
| 3 | Offering *terms*: warrants, registered direct, variable-rate; size vs market cap | 424B5, 8-K 1.01/3.02 text | Good on average returns | Yes, to 2021 | Medium |
| 4 | Reverse-split ratio of 1:20 or more | Prices, 8-K 5.03 | Strong but non-peer-reviewed | Yes | Very low |
| 5 | Pending trial readout for small biotech | ClinicalTrials.gov | Extreme tails, no avoidance test | Partly | High (name matching, date noise) |
| 6 | Text similarity, Risk Factors section | EDGAR text | Very small | Mixed | Medium (same download as 1) |
| 7 | M-score, fraud models | XBRL | Weak after 2001 | No | Low |

- **Short interest is usable from 2018.** I counted the project's `data/short_interest.csv.gz`: about 9,500 tickers in 2018 and 13,000 in 2021, after a filter that keeps only exchange-listed names. So the FINRA statement about June 2021 does not match the files actually downloaded. Coverage before 2018 is not in the project.
- Expect modest gains. The best rule with a comparable horizon separates the avoided 10% by about 6-7 points over 6 months. The project's own 2021-2026 AUC of 0.52 warns that this may shrink further.
- Testing many flags on the same 2021-2026 window adds selection risk. Fix two or three rules in advance: GC doubt, 3 or more of the 5 flags, and financing with warrants.

### Gaps
- Whether ClinicalTrials.gov's API exposes past versions of records (needed for backtests without look-ahead) was not confirmed; the documentation page returned no readable text.
- I did not check how many filers use the going-concern XBRL tag; text matching is safer until that is known.
- None of these signals was tested on the project's data in this task.
