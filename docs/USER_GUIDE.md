# TFPS — TradFi Pressure Score

**Exploring the relationship between Wall Street and Bitcoin**

*An illustrated handbook for traders, curious market observers and quantitative researchers*

Jorge Steffen · ayana aiLab · TFPS v90 1.3  
Second illustrated edition · 28 December 2026

> How much influence does Wall Street have on the price of Bitcoin? That is the question that led me to develop TFPS.

![Bitcoin on a five-minute chart with the one-hour TFPS model, STANDARD dashboard and adaptive IMPULSE band.](assets/charts/02-quick-start-5m.webp)

*Figure 1 — An hourly view of macro pressure below a five-minute Bitcoin chart. Even when price moves quickly, STATE and the adaptive IMPULSE band let you keep the broader environment in view (BYBIT:BTCUSDT.P, FIXED 60, STANDARD).*

**How to read this handbook.** If this is your first encounter with TFPS, start with chapters 1–5 and keep a chart open as you read. Chapters 6–9 bring the readings together into an everyday routine. If you enjoy looking under the hood, chapters 10–14 explain the mathematics, timing and tests. You can get comfortable with the indicator long before you need any of the equations.

One small tip as you explore the examples: when you scroll back through your chart, the dashboard continues to describe the latest model event. Read the historical line and bars in their own time context.

## Contents

1. [Why TFPS exists](#1-why-tfps-exists)
2. [Four markets, four perspectives](#2-four-markets-four-perspectives)
3. [Your first chart](#3-your-first-chart)
4. [STATE and IMPULSE: two different questions](#4-state-and-impulse-two-different-questions)
5. [Learning to read the chart](#5-learning-to-read-the-chart)
6. [Coupling: how closely do markets move together?](#6-coupling-how-closely-do-markets-move-together)
7. [A conversation with the dashboard](#7-a-conversation-with-the-dashboard)
8. [When markets sleep and Bitcoin keeps moving](#8-when-markets-sleep-and-bitcoin-keeps-moving)
9. [Extremes, context and a daily reading routine](#9-extremes-context-and-a-daily-reading-routine)
10. [Inside the engine](#10-inside-the-engine)
11. [Time, evidence and confirmation](#11-time-evidence-and-confirmation)
12. [What has actually been tested?](#12-what-has-actually-been-tested)
13. [Troubleshooting and FAQs](#13-troubleshooting-and-faqs)
14. [Reproducibility and further reading](#14-reproducibility-and-further-reading)

---

## 1. Why TFPS exists

Between 2020 and 2025, Bitcoin became increasingly integrated into traditional finance as institutional investors and Wall Street entered the market. That development raised a question I wanted to investigate: **How much influence does Wall Street have on the price of Bitcoin?**

I began by examining Bitcoin’s relationship with four aspects of traditional finance: equity risk appetite, market stress, the US dollar and Treasury yields. SPY, VIX, DXY and US10Y provide a measurable representation of these four dimensions.

TFPS approaches the question from three complementary perspectives. **STATE** describes the prevailing macro conditions, **IMPULSE** measures recent changes in macro pressure, and **COUPLING** examines the strength and direction of historical relationships between the individual sources and Bitcoin. Together, they help us investigate when traditional markets and BTC move in concert, when they diverge, and how those relationships change over time. Establishing how much of a price movement is actually caused by Wall Street would require a separate causal analysis.

### What changed since the legacy TFPS?

In the original TFPS, I made a simplifying assumption: I used the NYSE trading calendar as a proxy for the clock of the entire traditional financial system. I underestimated how much the differences in trading hours mattered, and I owe users of the earlier version an apology. Looking more closely at the actual feeds opened up a surprisingly intricate set of questions. When is a market open? When does a bar really become available? And how do we compare it fairly with a market that trades around the clock?

With help from Qwen and ChatGPT, I revisited the model from the ground up. Each source now has its own freshness classification. IMPULSE consumes a new source return only once. COUPLING matches the actual source-close boundaries to BTC prices. WHY explains how the score changed, and the adaptive IMPULSE band puts unusual movements into perspective using earlier observations. Along the way, I also reconsidered the visual language: the chart should invite you to study a situation, with room for your own judgement.

What matters to me most about this update is that you can understand where a reading comes from, when the data arrived and how much confidence to place in the available evidence. That makes the indicator much more interesting to work with.

## 2. Four markets, four perspectives

| Source | The question it helps answer | Model orientation | Starting weight |
|---|---|---|---:|
| SPY — equity risk appetite | Are U.S. large-cap equities relatively strong? | Strength → support | 35% |
| VIX — market stress | Is expected equity volatility relatively high? | Higher stress → headwind | 20% |
| DXY — dollar strength | Is the U.S. dollar relatively strong? | Strength → headwind | 30% |
| US10Y — opportunity cost | Are long-term U.S. Treasury yields relatively elevated? | Higher yields → headwind | 15% |

SPY represents the equity environment through an ETF tracking the S&P 500. VIX is a gauge of implied U.S. equity volatility. DXY measures the dollar against a currency basket. US10Y is a yield, expressed in percent, rather than the price of a Treasury bond.

These four markets represent distinct aspects of traditional finance. The dollar may be strengthening while equity appetite improves. Falling yields might ease opportunity costs, or accompany weakening economic expectations. Such disagreements are especially useful for understanding the composition of the macro score.

The signs in the table are the economic assumptions on which I built the model. Markets change, so I wanted you to be able to examine the observed relationships separately through COUPLING.

![Four source streams, two model features, and the independent coupling path.](assets/diagrams/01_model_pipeline.svg)

*Figure 2 — From four market feeds to two macro readings. A separate hourly engine examines the historical relationships with Bitcoin.*

### Why these four markets?

Bitcoin's relationship with traditional finance has evolved. Nguyen (2022) found equity-return and volatility spillovers during turbulent periods, with weaker evidence outside them. Akyildirim et al. (2020) documented links between cryptocurrency volatility and traditional-market stress that became stronger in turbulent conditions. This gives SPY and VIX distinct roles: one describes equity appetite, the other the price of equity-market uncertainty.

The dollar is another dimension of the macro picture. Dollar strength can accompany tighter global financial conditions, but the relationship with Bitcoin is far from mechanical. Al-Mansouri (2025) found that BTC's inverse co-movement with DXY was less consistent than that of conventional assets. That makes the dollar a useful contextual variable whose actual relevance should be observed, rather than taken for granted.

Long-term Treasury yields add a perspective on opportunity cost and financial conditions. Research on monetary-policy transmission finds that tightening can weigh on crypto markets (Che et al., 2023). Yet a Chicago Fed working paper from 2026 found a rising Bitcoin equity exposure while the estimated exposure to ten-year Treasury **bond returns** was indistinguishable from zero (Drexler et al., 2026). Bond returns are different from yield changes, and policy shocks are different from ordinary yield movements.

For me, these studies make a compelling case for looking at all four markets together. They also give us good reason to keep checking how their relationships evolve. TFPS turns those economic hypotheses into a readable macro context; COUPLING lets you see the relationships in the historical data. The literature motivates the inputs, while the precise TFPS weights, transformations and predictive value need their own evidence. See [the macroeconomic research references](#research-behind-the-macro-model) in Chapter 14.

## 3. Your first chart

I have set up TFPS so you can get started without touching an advanced setting. The defaults give you an hourly macro perspective, while your Bitcoin chart can stay on the timeframe you enjoy trading.

### Set up in a minute

1. Open a BTC chart. A 5m, 15m or 1h chart makes the timing especially intuitive.
2. Add **TFPS — TradFi Pressure Score**, and check the version in the dashboard.
3. Leave **Follow chart timeframe** off and **Fixed analysis timeframe** at **1 hour (60)**.
4. Use **STANDARD** and choose the dashboard theme that matches your chart.
5. Keep the four prior weights and coupling settings at their defaults while learning the indicator.
6. Read the dashboard's **FEEDS** and **REL** rows alongside STATE and IMPULSE.

| Settings group | Publication defaults |
|---|---|
| Quick Start | Follow off · Fixed 60 · Dark · STANDARD |
| Macro sources | AMEX:SPY · CBOE:VIX · TVC:DXY · TVC:US10Y |
| BTC Reference Feed | CRYPTO:BTCUSD |
| Coupling & Evidence | Enabled · 60 minutes · 120 valid pairs per factor |
| Advanced Model | SPY 35%, VIX 20%, DXY 30%, US10Y 15% · max weight setting 50% · IC lookback 200 pairs |
| Visual Experience | Histogram, guide levels, adaptive band, extreme circles and exhaustion crosses on · momentum diamonds off · reference lookback 100 eligible observations |

If you are updating an older version, take a moment to check your inputs: TradingView may retain the study’s previous settings. You may also see slightly different symbol names in different parts of TradingView. An alias can refer to the same effective series; a genuinely different exchange or delayed feed can produce different observations. For a careful comparison, check the effective feeds and session settings.

### Two clocks, not one

Suppose you trade on a five-minute chart and leave TFPS at one hour. Bitcoin can draw twelve price candles in the time represented by one hourly model interval. TFPS retains the broader macro rhythm rather than manufacturing twelve independent traditional-market observations.

Why start at one hour? It is a useful common cadence for four very different markets: it reduces short-term noise, is suitable for the feed resolutions used in the original validation, and keeps the model from treating an unchanged source as a new observation. The actual frequency of usable updates still depends on the selected symbols and feed entitlements.

For a slower perspective, try a 1h chart with FIXED 240 (four hours). The STATE and IMPULSE calculations use the selected analysis timeframe; the coupling engine still examines hourly returns. A chart at or below the selected model timeframe is the clearest way to observe the model's event sequence. On a coarser chart, lower-timeframe observations can be lost and the adaptive envelope is deliberately suppressed.

![One-hour Bitcoin chart with a four-hour macro model, while the independent hourly coupling panel remains available.](assets/charts/08-hourly-chart-fixed4h.webp)

*Figure 3 — A slower macro perspective on a one-hour BTC chart. The four-hour model (FIXED 240) describes the broader backdrop while COUPLING continues to examine hourly relationships independently.*

## 4. STATE and IMPULSE: two different questions

Start with the two readings individually. Once you get used to seeing how they interact, the chart becomes much easier to understand.

**STATE** asks: *What kind of macro environment are we in?* It combines the normalized levels of the four factors into a score bounded by −1 and +1.

**IMPULSE** asks: *What has just changed in the traditional markets?* It combines the most recent eligible factor returns, using separate normalization and the effective factor weights. A positive IMPULSE describes more supportive recent factor momentum. A negative one describes growing headwinds. STATE can be positive while IMPULSE is negative, and vice versa.

Think of STATE as the prevailing wind and IMPULSE as the latest gust. A headwind can begin to ease without becoming a tailwind. This is often more informative than watching the color of the line alone.

![Four combinations of STATE and IMPULSE.](assets/diagrams/03_state_impulse_matrix.svg)

*Figure 4 — Four combinations worth recognizing: the prevailing conditions on one axis, the latest shift in pressure on the other.*

### A real dashboard example: headwinds, but easing

![RESEARCH dashboard showing STATE −0.24 HEADWIND, IMPULSE +0.18 POSITIVE and the individual factor rows.](assets/charts/01-research-dark.webp)

*Figure 5 — Headwinds are easing: STATE is −0.24 while IMPULSE is +0.18. REL is 58/100, and the factor rows reveal mixed freshness: SPY is LATE, VIX is EXP, and DXY and US10Y are OK. (1h chart, FIXED 60, RESEARCH.)*

Notice how much more the two scores tell us together. The modeled backdrop is still adverse, yet the latest pressure is shifting in a supportive direction. The dashboard's THESIS describes this as headwinds easing. Source freshness is mixed, so the quality row matters as much as the direction of the reading.

A useful question here is whether the improvement broadens to more sources or remains a short-lived change. Watch how Bitcoin itself responds. Its own liquidity, positioning and news can tell a very different story from the macro reading.

## 5. Learning to read the chart

### The visual vocabulary

| Element | How to read it |
|---|---|
| Cyan / blue STATE line | Model score above +0.2: supportive conditions. |
| Grey STATE line | Between −0.2 and +0.2: relatively neutral macro balance. |
| Amber / yellow STATE line | Model score below −0.2: headwinds. |
| Guide lines at ±0.5 | Stronger directional macro regimes. |
| Fine vertical cyan / amber shading | Strong regime background when STATE exceeds +0.5 / drops below −0.5; softened for light theme. |
| Grey IMPULSE bars | Recent factor momentum. Sign is conveyed by position above or below zero; opacity conveys magnitude. |
| Grey adaptive envelope | Usual recent IMPULSE range, evaluated using previous eligible model observations. |
| Cyan / amber circles at pane edges | A newly qualified impulse exceeded the upper / lower adaptive limit. |
| X-cross on STATE | An opposing momentum turn within an already established statistical extreme phase. |
| Optional diamonds | Confirmed STATE momentum turns; off by default. |

The line becomes more or less vivid as STATE acceleration changes. I chose cyan, amber and neutral grey as a restrained visual language: conditions, momentum and unusual events each have their own place. The meanings stay the same in both themes. My aim is to make the changes easy to see without making every change feel urgent.

### Why blue and amber?

Two charts can display identical numbers and still feel very different. Color is part of that experience. In a series of eight experiments, Bazley, Cronqvist and Mormann (2021) found that presenting financial information in red influenced willingness to take risk, return expectations and investment choices. Blue and yellow did not produce the same effects in their experiments, and the response to red differed across cultural contexts.

That finding helped shape my choice of cyan for macro support, amber for headwinds and grey for balance. There is also a practical accessibility reason: the traditional red–green distinction can be difficult for people with common forms of color vision deficiency. Numerical signs, position relative to zero, text labels and marker shapes give you several ways to read the same information.

I also wanted the chart to give you room to think. The subtle regime tint, grey histogram and removal of entry-like triangles are deliberate choices. A dot draws your attention to an unusual event; what you make of it is up to you. This approach reflects broader concerns about interface design that can foster unnecessary urgency in retail investing.

These studies helped me make the design decisions. Their findings concern human behaviour and visual perception; the effect of this particular TFPS interface on trading behaviour, brain activity or performance is still unmeasured. Formal accessibility testing across different forms of color vision deficiency would be a welcome next step.

### The adaptive IMPULSE band

Start by looking at the grey area around the histogram. It gives you a sense of the **recent scale and distribution** of macro impulses. Its boundaries adapt as the reference history changes. When an eligible bar extends beyond one of them, a circle can draw your eye to the unusual observation at the corresponding edge of the pane.

The fixed STATE guide levels help you read the macro regime. The adaptive band tells a different story: how unusual recent IMPULSE values are compared with their own history. It can be asymmetric around zero. Its limits describe the recent distribution; a confidence interval or a reversal probability would require a different statistical construction.

The sequence matters: compare the new impulse against the previous reference window, mark a qualifying exceedance, **then** insert the new observation. This keeps the impulse from moving its own threshold before it is evaluated.

![Illustrative adaptive band with a positive exceedance, a closure gap and a negative exceedance.](assets/diagrams/08_impulse_envelope.svg)

*Figure 6 — An unusually large positive impulse, a period of market closure and an unusually large negative impulse. Each circle marks an exceedance of the preceding adaptive range.*

An eligible impulse needs a confirmed model event, at least one current source, acceptable freshness for all four sources, a newly observed source return and valid returns for the newly observed sources. A scheduled stale source can coexist with a current one. The range can therefore stay visible while the next publication is pending; a new marker still requires eligible evidence.

The default reference needs 100 previous eligible impulses. Once the 101st eligible event arrives, TFPS can make its first threshold comparison, provided the reference has sufficient dispersion. Only qualified macro observations fill the reference; on holidays and during gaps, its count can pause.

### Three personalities, one model

**COMPACT** is for a busy execution or monitoring chart. It keeps the essentials close to price, with a small set of factor chips and a concise context line.

![COMPACT dashboard in a dark chart.](assets/charts/03-compact-dark.webp)

*Figure 7 — COMPACT keeps the essential macro readings close to price, leaving more room for the rest of your chart. (1h chart, FIXED 60.)*

**STANDARD** is the everyday analytical view: STATE, IMPULSE, MOM, DIRECTION, WHY, THESIS and FEEDS help you build a coherent narrative of the macro environment.

![STANDARD dashboard in light theme.](assets/charts/04-standard-light.webp)

*Figure 8 — The STANDARD view on a light chart. Cyan, amber and grey retain their familiar meanings, with softer regime shading against the white background. (1h chart, FIXED 60.)*

**RESEARCH** adds per-factor observations, contribution, effective weight, freshness, IC horizons and grid diagnostics. It is the natural home for deeper investigation, calibration work and debugging.

![RESEARCH dashboard in light theme.](assets/charts/05-research-light.webp)

*Figure 9 — RESEARCH opens up the factor rows, weights, freshness and additional diagnostics. For the dark-theme version of the same view, see Figure 5. (1h chart, FIXED 60.)*

Changing the UI profile or visual toggles changes presentation. Changing a feed, prior weight, analysis timeframe or statistical lookback changes an analytical assumption and can change the results. Keep that distinction in mind when comparing charts.

## 6. Coupling: how closely do markets move together?

The four-factor model begins with economic assumptions. But how do the individual markets actually move with Bitcoin? I wanted you to be able to investigate that question separately. COUPLING is where to look.

It measures historical **same-interval co-movement** between each traditional-market factor and the BTC reference feed. A positive Pearson correlation means that the two series tended to move in the same direction over the accepted hourly intervals; a negative one means that they tended to move in opposite directions. A small coefficient indicates little measured linear co-movement in the sample.

### Why timing is the heart of this calculation

Picture a BTC candle that closes at 11:00 UTC and an ETF candle that closes at 11:30. Both may be labelled hourly, but they describe different periods. A volatility feed may have another offset again. Matching candles by position or insisting on identical hourly opening times either loses valid data or risks comparing different intervals.

TFPS instead obtains confirmed BTC five-minute closes and retains timestamped endpoints. It finds the BTC prices at the actual closing boundaries of consecutive full-length source observations. The factor and Bitcoin returns then describe the same elapsed interval. Shortened or discontinuous intervals are excluded and counted separately; missing endpoints are excluded rather than interpolated.

![Time-aligned source and BTC return intervals.](assets/diagrams/02_interval_matching.svg)

*Figure 10 — Both returns describe the same hour, from 10:30 to 11:30 UTC. TFPS uses BTC prices at the actual source boundaries, even when the ordinary hourly BTC candles close on the hour.*

![Hourly coupling pair admission and correlation.](assets/diagrams/05_coupling_validation.svg)

*Figure 11 — Only full-hour source intervals with both matching BTC endpoints enter the hourly sample. US10Y is compared through yield changes in basis points; a log-return alternative is retained for diagnostics.*

### The evidence panel

- **Strength** summarizes absolute correlations with fixed reference weights and evidence coverage, so it expresses the degree of co-movement rather than a bullish or bearish direction.
- **Pairs** is the total number of retained matched observations across the factors. By default, up to 120 per factor are retained, or 480 across four factors.
- **Cover** summarizes the evidence in the retained pair window. Read it alongside Pairs and the per-source observations to understand the coverage of the available sample.
- **Last** identifies the latest verified coupling update. During inactive periods, the latest qualified result can remain available.
- **Mixed relationships** means directions or strengths should be considered factor by factor. The RESEARCH view exposes the signed summary and evidence details.

The minimum reporting sample is 30 matched pairs per factor; the split-window stability heuristic requires at least 60. These thresholds improve interpretability, but a correlation is still sample-dependent. A strong correlation describes co-movement within the sample. Establishing causation or a predictive lead calls for additional evidence.

### Why four-hour charts say UNAVAILABLE

Coupling has its own 60-minute interval, independent of the model timeframe. The current implementation requires a **chart timeframe of one hour or less** to retain its hourly evidence. It withholds the result on a 4h or daily chart rather than offering an incomplete comparison.

| Chart | Analysis model | STATE / IMPULSE | 1h coupling |
|---|---|---|---|
| 5m or 15m | 1h | Available | Available |
| 5m | 4h | Available | Available |
| 1h | 4h | Available | Available |
| 4h | 4h | Available | Unavailable |
| 1D | 1D | Available | Unavailable |

Availability presupposes usable source and benchmark history. Other configurations may require their own verification.

![Four-hour chart and four-hour macro model with coupling explicitly marked unavailable.](assets/charts/09-4h-chart-fixed4h.webp)

*Figure 12 — The four-hour chart still shows STATE, IMPULSE, WHY, the band and extreme circles. The header tells you that the separate hourly coupling calculation requires a chart of one hour or less. (4h chart, FIXED 240.)*

If you like four-hour macro analysis but also enjoy watching the relationships between markets, try the 1h chart with FIXED 240 in Figure 3. You get both perspectives side by side.

## 7. A conversation with the dashboard

The dashboard is designed to answer the questions that naturally follow one another:

| Field | Your question |
|---|---|
| STATE | What kind of modeled macro backdrop do I have? |
| IMPULSE | How is that backdrop being challenged or reinforced by recent source movements? |
| MOM / DIRECTION | Is the STATE's event-level momentum accelerating, fading or steady? When was it measured? |
| WHY | Which model contributions explain the last STATE change? |
| THESIS | How can I summarize those readings in a sentence? |
| FEEDS | Which sources are current, expected stale, late or unavailable? |
| REL | How does the model's internal quality heuristic rate the context? |
| COUPLING | How closely have the sources co-moved with BTC in the accepted hourly sample? |

### WHY makes a change explainable

When STATE changes, WHY lets you trace the move back to the factors that contributed to it. Knowing how the score changed adds an important layer of explanation to the number itself.

In Figure 5, WHY reports ΔSTATE −0.046 at 13:00 UTC, with US10Y (−0.059) and VIX (+0.018) as the two displayed movers. The two values oppose each other; smaller factors and nonlinear terms complete the change. They are in STATE units, so they can be compared on the same scale.

THESIS steps back and describes the current composition. A market can be the strongest contributor to the overall backdrop while another drives the latest change. Learning to distinguish level from movement is one of the most rewarding habits you can develop with TFPS.

![The WHY accounting chain from prior and current snapshots to the reconciliation gate.](assets/diagrams/04_why_accounting.svg)

*Figure 13 — Follow a change in STATE back to its components. WHY ranks the contributions by absolute size, retains their signs and checks that the full accounting reconciles. The dashboard shows the leading terms.*

## 8. When markets sleep and Bitcoin keeps moving

Take a look at Bitcoin over a weekend. It may travel thousands of dollars while some of the markets around it are closed. The gaps in TFPS show where the stream of fresh traditional-market observations stops while BTC carries on.

TFPS evaluates source time and expected publication separately. The labels in the FEEDS panel tell a practical story:

| Feed label | Reading |
|---|---|
| OK / CURRENT | The source is within the model's currentness tolerance. |
| EXP / EXPECTED_STALE | Older data are expected under the modeled publication schedule. |
| LATE / UNEXPECTED_STALE | A publication is overdue during an expected window. |
| NA / NO_DATA | No usable confirmed source observation is available. |

If you are curious about the numbers beside FEEDS, gaps and short count excluded coupling intervals; cov describes the evidence window. A gap can reflect the interval rules as well as a genuine data outage. When coupling is disabled or unsupported, zero counters simply mean that there is no corresponding coupling accounting.

![BTC continues through a holiday and weekend while TFPS has intentional gaps.](assets/charts/06-holiday-gap-5m.webp)

*Figure 14 — Bitcoin keeps moving through the Christmas holiday and weekend. Gaps in the STATE line and band help you see when fresh macro context is absent. (5m chart, FIXED 60; 21–28 December.)*

The display distinguishes **ACTIVE**, **MARKET_CLOSED**, **DATA_UNAVAILABLE** and **UNKNOWN_CALENDAR**. During a recognized full closure the STATE line becomes transparent. Its last numerical value can remain in model memory, and the plotted IMPULSE has zero height when all macro sources are classified inactive. During data interruptions the latest band may be held while a source is current or expected to publish, but fresh circles require eligible events. When all sources are neither current nor expected, the band is hidden.

![Availability decision for STATE line presentation.](assets/diagrams/07_freshness_decision.svg)

*Figure 15 — How the display responds to source activity and expected market schedules. The corrected weekly rule recognizes regular weekends even beyond the explicit holiday calendar, subject to the source activity and publication checks.*

### The calendar is part of the methodology

The explicit holiday/early-close calendar covers 2026–2027; weekly schedules and publication tolerances additionally model source cadence. Other historical dates can have incomplete holiday knowledge. A regular weekend is recognizable from the weekly clock, while an uncovered weekday holiday cannot be certified from a missing calendar entry. Provider sessions, delays and exceptional closures can differ from exchange calendars.

A holiday is quite different from a feed that unexpectedly stops updating. TFPS tries to distinguish the two using its calendar and source clocks. When the schedule is uncertain, check the affected symbol directly; provider sessions can differ from exchange calendars.

### REL: how much context is available?

REL runs from 0 to 100. It blends a session-aware freshness score (30%), stored observation depth (30%), an IC magnitude tier (20%) and the proportion of positive oriented factor contributions (20%). This last term measures supportive alignment, not symmetric agreement in both directions. The score therefore reflects the model's design choices as well as data completeness.

Think of REL as a prompt to take a closer look. When the value is low, inspect freshness, observation depth and the factor composition. It summarizes the model’s internal quality criteria. A calibrated probability of a profitable trade would require a separate study, and a full coupling window can coexist with a low REL.

## 9. Extremes, context and a daily reading routine

Unusual macro conditions offer a useful opportunity to examine how Bitcoin responds. In Figure 5, the cyan STATE region in mid-December accompanies several unusually large impulses. Elsewhere, the amber regions and lower circles highlight a very different background. Look at what Bitcoin was doing in both situations, especially when it seems to ignore the macro backdrop.

The dots record unusual **IMPULSE** relative to the prior adaptive range. An **exhaustion cross** concerns STATE: a previously established extreme regime is followed by an opposing confirmed momentum turn. Optional diamonds indicate a confirmed slope turn with sufficient acceleration. All have a different statistical meaning. The old extreme-entry triangles were removed to simplify the visual language.

### Three things to look for

**A supportive macro backdrop that begins to cool.** STATE remains cyan while grey bars move below zero. This invites you to examine whether the weaker momentum is persistent or confined to one factor.

**An adverse backdrop that begins to ease.** STATE remains amber while IMPULSE becomes positive, as in Figure 5. WHY and FEEDS can help you distinguish broad improvement from an isolated change.

**A price move against the prevailing environment.** Bitcoin may rally into a macro headwind or fall during supportive conditions. Such divergences are useful observations in their own right. They help frame a question about other forces influencing BTC, including its own liquidity, positioning or news.

### A five-step reading routine

1. Observe the BTC price structure on your preferred timeframe.
2. Read STATE and IMPULSE together, without jumping from a color to a trading conclusion.
3. Check REL and FEEDS. Have the four sources actually provided recent observations?
4. Examine WHY and the factor detail if the score has changed materially.
5. Consult coupling if available: which relationships recently mattered, and how much evidence supports them?

As you try this routine, give as much attention to the examples that surprise you as to those that fit your expectations. Sometimes the indicator appears to anticipate price; sometimes the relationship is quite different. Those are the observations from which interesting research questions grow. Establishing a reliable lead or reversal success rate calls for a controlled experiment.

---

## 10. Inside the engine

How do four very different markets become the two readings on your chart? Let's follow the journey of a single macro observation, from the moment a source candle closes to the number you see in the dashboard.

There are only a few core ideas: measure where each market stands and how it moved, put those readings on a comparable scale, decide which direction is supportive for Bitcoin under the model, then combine the factors. From there, TFPS can recognize unusual impulses, explain changes in STATE and examine historical relationships with future BTC returns.

You can follow the entire chapter without using a formula. Each section also has an expandable **Technical details** note with the exact mathematics and implementation rules. The small numerical examples are illustrative, using hypothetical values rather than measured market results.

### 10.1 Two features from each market

A market can be trading above its recent average and still be falling right now. TFPS needs to distinguish those two situations.

Take SPY as a simple example. Suppose its latest confirmed close is 102, its average over the last 20 source candles is 100, and its preceding close was 103.

- **STATE's starting point:** 102 is above the recent average of 100. That describes the level of the market relative to its recent history.
- **IMPULSE's starting point:** 102 is below the previous close of 103. The latest movement has been downward.

Both statements are true at the same time. That is why the main line and histogram can tell different stories. The model calculates these two features separately for each of the four sources, using confirmed observations at the chosen analysis timeframe.

The calculation uses logarithmic ratios, a common way of expressing relative changes rather than changes in dollars or index points. For a Treasury yield, the model works with the yield level itself; COUPLING uses a different, yield-change measure, as explained in Chapter 6.

<details>
<summary>Technical details — Feature definitions and source observations</summary>

For each source $i$, let $C_{i,t}$ be its confirmed closing level at model observation $t$. Two features are evaluated in the source timeframe:

$$
q^S_{i,t}=\ln\left(\frac{C_{i,t}}{SMA_{20,i,t}}\right),\qquad
q^I_{i,t}=\ln\left(\frac{C_{i,t}}{C_{i,t-1}}\right).
$$

The first is a log distance from a twenty-bar simple moving average; the second is a one-bar log return. For the main model, US10Y uses its positive yield level in these transformations. Its coupling measurement, described separately in chapter 6, uses yield changes in basis points.

</details>

### 10.2 Put unlike markets on a common scale

A one-percent move in SPY need not mean the same thing as a one-percent move in VIX. Each market has its own rhythm and characteristic range of movements. Giving every raw percentage change the same significance would ignore that difference.

TFPS compares each feature with its own recent history, using the last 50 source bars by default. Imagine arranging those 50 readings from smallest to largest:

- The **median** is the middle of the ordered readings. It gives us a reference for what is typical.
- The **interquartile range** (IQR) spans the middle half of the readings. It gives us a sense of how widely typical observations vary.
- The **normalized score** expresses how far a new feature is from that middle, relative to this usual spread. Values are capped at −3 and +3 to limit the influence of a single exceptional reading.

This lets an unusually large movement in a relatively quiet market receive appropriate attention, even when its raw percentage change is smaller than a routine move in another market.

A value near zero means the feature is near its recent statistical centre. Missing observations require special treatment: TFPS uses a neutral contribution for missing or invalid raw data and shows freshness separately. Neither a neutral fallback nor a lack of sufficient history should be mistaken for a confidently measured quiet market.

<details>
<summary>Technical details — Robust normalization and missing values</summary>

A change of one percent in an ETF and a change of one percent in a volatility index do not necessarily have equal significance. Rather than combine their raw values, TFPS measures each feature relative to its own rolling 50-source-bar distribution.

The median is the center, with an interquartile range (IQR) giving the robust scale:

$$
z=\operatorname{clip}_{[-3,3]}
\left(\frac{q-Q_{50}}{\max((Q_{75}-Q_{25})/1.349,10^{-10})}\right).
$$

Here $Q_{25},Q_{50},Q_{75}$ are the rolling quartiles. STATE and IMPULSE are normalized separately. The choice of median, IQR and clipping reduces the influence of exceptional observations without assuming a normal distribution.

A missing or invalid raw input contributes a neutral placeholder directly, rather than normalizing the placeholder into artificial pressure. Unavailable quartile history can still prevent a usable normalized value. Freshness makes the data distinction visible, although IC history can contain neutral placeholders. That limitation matters when interpreting adaptive weights.

</details>

### 10.3 Economic orientation

Once the readings are comparable, we need to put their directions into a common language. Rising SPY is generally associated with greater risk appetite in the model. Rising VIX, dollar strength and elevated yields are treated as potential headwinds.

| If the normalized feature is positive | TFPS orientation |
|---|---|
| SPY | Supportive (+) |
| VIX | Headwind (−) |
| DXY | Headwind (−) |
| US10Y | Headwind (−) |

For example, if the normalized DXY feature is +1, the oriented value becomes −1. A DXY feature of −1 becomes +1. The underlying data stay the same; the sign simply expresses the economic interpretation used by TFPS.

This convention is an explicit hypothesis about the macro environment, not a law that every market must follow. COUPLING lets you see whether the observed relationships agree with it, and how they evolve.

<details>
<summary>Technical details — Sign convention</summary>

Assign SPY a positive orientation and VIX, DXY and US10Y negative orientations. Multiplying each normalized value by its orientation transforms them into a common language: positive means supportive *under the model's hypothesis*. The observed sign of each relationship can change as market conditions evolve.

</details>

### 10.4 Why the weights matter

All four markets matter to the model, but there is no reason to assume that they matter equally. This is where the weights come in.

The starting weights are SPY 35%, VIX 20%, DXY 30% and US10Y 15%. They reflect the original research into correlations over 2020–2025. The original calibration record is not reproducibly established, so these are transparent starting choices rather than proven optimal values.

TFPS can gradually adjust the mixture as historical evidence accumulates. Suppose an oriented SPY reading has repeatedly been followed by BTC returns that move in the same direction. Once enough of those pairs have matured, SPY's historical association can influence its weight. The model retains a connection to the starting weights, and the default 50% individual cap prevents any one source from taking over the entire score.

Crucially, a signal and its subsequent BTC return become a usable pair only after that return has been observed. The model uses the available historical association, not a future return that is still unknown. Section 10.8 explains this evidence measure in more detail.

The independent COUPLING summary uses its own fixed reference weights; it remains a separate way to inspect the relationships.

<details>
<summary>Technical details — Evidence-based weight adjustment and constraints</summary>

The prior weights and their calibration provenance are described above. Adaptation is governed by matured historical evidence.

As completed signal-and-BTC-return pairs accumulate, the model can gradually incorporate evidence. For factor-specific oriented IC values, define $e_i=\max(0,IC_i)$, with unavailable evidence mapped to zero. The effective count $n$ is the smallest relevant matured count. Adaptation is inactive below 50 pairs; above that, its strength is:

$$
\lambda=\min\left(0.8,\log_{10}(n/20)\min(1,2\bar e)\right).
$$

Raw weights blend normalized priors $p_i$ and positive evidence, $u_i=(1-\lambda)p_i+\lambda e_i$, then undergo normalization and iterative redistribution against the configured concentration cap (default 50%). The code monitors nonnegativity, cap and sum invariants. All-zero priors fall back to equal weights.

I wanted historical evidence to influence the weights gradually, while retaining something of the original economic rationale and keeping any single factor from dominating the mix. Shrinkage and the cap express that balance. The IC used here describes the historical sample from which it was calculated.

Coupling, on the other hand, uses fixed 35/20/30/15 reference weights in its summary. The coupling statistics themselves do not change the direction or adaptive weighting of STATE.

</details>

### 10.5 Two composites, two meanings

We now have four comparable, oriented values and four weights. The simplest way to combine them is to multiply each value by its weight, then add the results. Try this deliberately small example using hypothetical normalized STATE features and the default weights.

| Source | Oriented value | Weight | Contribution to weighted input |
|---|---:|---:|---:|
| SPY | +1.00 | 35% | +0.35 |
| VIX | +0.50 | 20% | +0.10 |
| DXY | −0.50 | 30% | −0.15 |
| US10Y | 0.00 | 15% | 0.00 |
| **Total** | | **100%** | **+0.30** |

TFPS then compresses the weighted input into a smooth score between −1 and +1. In this example, +0.30 becomes approximately +0.15 STATE. Stronger inputs still produce more extreme scores, but their effect becomes progressively smaller as the score approaches its limits.

The same overall calculation is applied to the separate IMPULSE features. One important difference is timing: a source return is used for a new impulse only once. If TradingView carries an unchanged source value forward while waiting for the next update, it does not create another newly observed movement. This preserves the distinction between the last known macro backdrop and the latest actual change.

That is the practical reason the two outputs can disagree, even though they are built from the same four markets.

<details>
<summary>Technical details — Composite equations and source-event consumption</summary>

Let $s_{i,t}$ denote the oriented STATE features, $m_{i,t}$ the oriented IMPULSE features and $w_{i,t}$ the effective weights:

$$
S_t=\tanh\left(0.5\sum_i w_{i,t}s_{i,t}\right),
\qquad
I_t=\tanh\left(0.5\sum_i w_{i,t}m_{i,t}\right).
$$

The hyperbolic tangent maps the weighted input into a bounded score with diminishing sensitivity near the extremes.

For IMPULSE, a source's return is admitted to the current composite only when available and not previously consumed. At each confirmed model event the watermark advances for a newly encountered source timestamp. A carried-forward return makes no new IMPULSE contribution. Genuine zero returns retain their statistical meaning after normalization; a missing or previously consumed return contributes neutral zero. These mechanics are separate from STATE's level-based inputs.

This is why STATE and IMPULSE can differ substantially even when calculated from the same group of markets.

</details>

### 10.6 The adaptive envelope and extreme events

Once IMPULSE is on the chart, the next question is how unusual a movement really is. A bar of +0.4 might stand out during a quiet week and be fairly commonplace in a turbulent one.

TFPS keeps a rolling reference of earlier eligible IMPULSE readings. The adaptive band describes the centre and spread of that recent history; its default window contains 100 eligible observations.

Imagine the band's limits are currently −0.25 and +0.35, and a new qualified impulse reaches +0.42:

1. TFPS compares +0.42 with the upper limit of +0.35.
2. The bar exceeds the limit, so it receives a cyan extreme circle.
3. Only after that comparison does the new value enter the reference window.

This order matters. If the new impulse were allowed to widen its own band before it was assessed, the threshold could partly conceal the very event we wanted to recognize. Figure 6 illustrates the sequence.

The **exhaustion cross** concerns a different question about STATE. After the model recognizes an extreme regime, a sufficient turn in the opposite direction can mark a change in its momentum. The entry and exit thresholds differ so the regime does not switch back and forth every time the score moves close to a boundary.

Both markers invite a closer look at an unusual market situation: one concerns the latest impulse, the other a turn within an already established STATE extreme.

<details>
<summary>Technical details — Envelope, STATE extremes and momentum rules</summary>

Let $H_t$ contain the previous $N$ eligible IMPULSE values (default $N=100$). When this reference is full and its dispersion is usable, compute:

$$
c_t=Q_{50}(H_t),\qquad
r_t=\frac{Q_{75}(H_t)-Q_{25}(H_t)}{1.349}.
$$

$$
L_t=\max(-1,c_t-2r_t),\qquad
U_t=\min(1,c_t+2r_t).
$$

Require $r_t>10^{-6}$. Compare the new eligible impulse $I_t$ strictly with the limits: upper circle if $I_t>U_t$; lower circle if $I_t<L_t$. Only after comparison does the bounded FIFO reference receive the new value. The envelope is held between eligible events and cleared at an eligible event if its reference has insufficient dispersion. Visual toggles and closure visibility are separate from its mathematical reference.

STATE extremes use a separate reference of earlier eligible weighted STATE inputs, before the tanh transformation. The robust standardized composite enters a support/headwind extreme at $z\geq2$ or $z\leq-2$. Exit thresholds are +1.25 and −1.25, providing hysteresis. An opposing momentum turn in the established prior phase can produce one exhaustion cross before that phase resets.

Momentum itself is measured across accepted STATE events: slope is the difference of the current and previous scores; acceleration is the difference of consecutive slopes. A turn must satisfy the sign crossing and the corresponding acceleration threshold of 0.01 in score units. No per-five-minute resampling is implied by a fixed hourly model.

</details>

### 10.7 WHY: a verifiable ledger of change

A change in a combined score is more interesting when we can explain what produced it. WHY looks at the previous and current accepted STATE observations and asks which parts of the model contributed to their difference.

Suppose the SPY-related contribution to a STATE change is +0.06 and the DXY-related contribution is −0.02. If all other effects net to zero, the total change is +0.04. A supportive movement from one source has been partly offset by a headwind from another.

In the actual model, both the normalized factor values and the weights can change. In addition, the final score goes through the smooth bounding transformation described in Section 10.5. WHY accounts for these effects as well, expressing them on the same STATE scale so that all terms together reconcile with the actual change.

Figure 13 shows the accounting process. The dashboard lists the leading effects by absolute size, while preserving their positive or negative signs. This makes it possible to connect the movement of the line with the markets that contributed to it, rather than merely guessing from whichever raw market moved the most.

<details>
<summary>Technical details — Exact decomposition and ranking</summary>

For the unbounded weighted STATE input $W=\sum_i w_i x_i$, midpoint expansion separates changes in factors and weights using the exact product identity

$$
\Delta W=\sum_i
\left[\bar w_i\Delta x_i+\bar x_i\Delta w_i\right].
$$

Where $\bar w_i$ and $\bar x_i$ are means across the previous and current events. The local gain of the bounding function is $g=0.5\,\mathrm{sech}^2(0.5\bar W)$. The model assigns the factor and weight effects in STATE units using $g$, accounts for the nonlinear residual $\Delta S-g\Delta W$, and retains the interaction/accounting residual. The full identity is checked against the actual score change at tolerance $10^{-6}$.

Source contributions and residual terms are ranked by absolute size, while their signs are preserved. The abbreviated WHY line reports only material top terms. Prior snapshots are replaced after this accounting step, preserving the previous event for the comparison.

</details>

### 10.8 Historical IC — exploring the horizons

Remember the original question behind TFPS: how much does Wall Street matter for Bitcoin, and when? The historical Information Coefficient (IC) helps investigate whether a reading has tended to be associated with the BTC return that follows it.

Imagine keeping a notebook. At each eligible observation, write down the signal you know at that time. After a particular horizon has passed, record the BTC return that followed. Over many completed pairs, the model calculates their Pearson correlation:

- A positive IC means higher readings tended to be followed by higher returns in that sample.
- A negative IC describes the opposite linear relationship.
- An IC near zero indicates a weak measured linear association.

TFPS evaluates the aggregate reading at 1-, 4- and 8-model-bar horizons. With a one-hour model, these correspond to nominal horizons of 1, 4 and 8 hours; with a four-hour model, they represent 4, 16 and 32 hours. The actual availability of observations can still be affected by trading schedules.

This is different from COUPLING, which compares movements over corresponding historical hourly intervals. IC also informs the gradual adaptation of weights described in Section 10.4. A compelling historical association can motivate further research; independent evaluation would be needed to establish lasting predictive usefulness.

<details>
<summary>Technical details — IC sample, horizons and eligibility</summary>

IC is the Pearson correlation between a stored signal and a subsequently matured BTC return. The aggregate score is evaluated over 1-, 4- and 8-model-bar horizons, and one-bar factor ICs supply the adaptive weighting evidence. The default lookback is 200 pairs. The horizon display requires at least 30 valid pairs at each horizon and a sufficient absolute IC; it labels the strongest qualifying historical association, including reversed signs where applicable.

Remember to read the horizons in model bars. With FIXED 240, four model bars represent a nominal sixteen hours rather than four hours. Calendar gaps and asynchronous feed behavior can affect observation availability. The IC tells you about association in the specified historical sample; a forecast claim would require independent evaluation.

</details>

## 11. Time, evidence and confirmation

For reliable cross-market analysis, it helps to distinguish five moments: the start of a source bar, its close, when its completed value becomes available to the script, the confirmed model-processing event and the chart-bar close.

The source feature tuple is requested at the analysis timeframe and uses previous-bar offsets inside the requested timeframe. The model update gate uses confirmed chart bars and, where chart and model timeframes differ, a change in the analysis period. Source timestamps are tracked individually. The independent hourly coupling path uses actual consecutive full-hour source closing boundaries and retained BTC five-minute endpoints.

For anyone testing a model, the distinction between the time a source bar closes and the time its value becomes available is essential. Assign each feature to the first decision time at which it was genuinely available. Otherwise, a historical chart can quietly give a model knowledge of the future.

There is a further distinction worth keeping in mind when working on TradingView. Historical results and live operation can differ because of bar merging, intrabar history limits, feed revisions and live rollback. We have checked historical pair alignment and observed live behavior in selected configurations. Complete equivalence between live readings and their reconstruction after a reload remains to be established.

### Why a 4h envelope can take much longer to appear on 5m

| Chart / model | Simulated first visible band | Approximate chart history |
|---|---:|---:|
| 5m / 1h | 1,429 chart bars | 5 days |
| 15m / 1h | 477 chart bars | 5 days |
| 1h / 1h | 120 chart bars | 5 days |
| 5m / 4h | 8,689 chart bars | 30.2 days |
| 1h / 4h | 725 chart bars | 30.2 days |
| 4h / 4h | 182 chart bars | 30.3 days |

To give you a practical sense of the difference, I have included the results of a deterministic synthetic market-clock simulation. In that simulation, a four-hour model on a five-minute chart needs about 30 days of loaded history before the first band appears. Actual requirements vary with sessions, valid returns and reference dispersion. What matters is the number of eligible macro observations already in the reference window.

![A 5m chart with FIXED 240 and no visible adaptive band in the historical viewport.](assets/charts/07-warmup-5m-fixed4h.webp)

*Figure 16 — The slower four-hour macro model is visible on the five-minute chart, but there is no visible adaptive band in this window. One possible reason is insufficient eligible history; the IMPULSE tooltip tells you the reference count. (5m chart, FIXED 240.)*

![The same approximate price viewport on a 5m chart with FIXED 60 and a visible band later in the window.](assets/charts/10-fixed1h-5m-comparison.webp)

*Figure 17 — With the same five-minute chart and a one-hour model, the band appears later in the window. The shorter model interval can accumulate eligible reference observations sooner. (5m chart, FIXED 60.)*

If the band is missing, hover over IMPULSE in the STANDARD or RESEARCH dashboard to inspect the warm-up status, prior eligible count or last held band. Also check that the chart is no coarser than the analysis timeframe and that the visibility setting is enabled.

## 12. What has actually been tested?

I wanted TFPS to be something you could inspect, question and understand. That is why a substantial part of this update went into testing the time alignment, event eligibility, numerical accounting and presentation, with independent review. The table below describes the questions we investigated and the scope of the answers.

![Evidence ladder: functional correctness, historical relationships, out-of-sample evidence and trading usefulness.](assets/diagrams/06_evidence_levels.svg)

*Figure 18 — From correct calculations to evidence of a useful relationship. Each step asks a different question and needs its own kind of test.*

| Question | Appropriate evidence | Current scope |
|---|---|---|
| Are the core scores / aligned pairs calculated as specified? | Source review, synthetic unit cases, independent reference comparison | Historical parity on tested 5m/15m/1h configurations |
| Does WHY reconcile? | Numerical reconstruction of ΔSTATE and ranked differences | Accounting identity tested within 1e−6 |
| Are impulses and extremes causal? | Consumed timestamps, prior-window tests, marker and closure controls | Offline event and envelope checks; representative v1.3 TradingView observations |
| Does the final weekly-closure fix preserve numerical outputs? | Code comparison and calendar-classification tests | Numerical sections unchanged in offline checks; final source compiled and rendered in TradingView. Targeted out-of-calendar weekend replay remains separate. |
| Does TFPS consistently lead BTC extrema? | Causal timestamps, independent targets, baselines, chronological holdout | Still an open research question |
| Does the indicator confer trading profitability? | Independent strategy evaluation including realistic costs and risk | Not established |

We put the indicator through a substantial set of checks of the model, event timing and numerical accounting, with focused tests of the adaptive band and weekly-closure display. The public verification suite now runs 135 tests, including checks of the release files, the corrected Bar Replay decision clock and the incremental-correlation parity that back the v1.3.1 performance work. After the last display correction, I compiled the final source and saw it running in TradingView on a Bitcoin hourly chart, and the operator subsequently verified the v1.3.1 candidate under the Pine Profiler and in Bar Replay. A targeted historical replay outside the holiday calendar and a full live-to-history comparison remain separate questions. The companion validation material records the configurations and individual checks for anyone who wishes to investigate further.

One particularly instructive result deserves a mention. An early study of whether TFPS might lead BTC extrema looked encouraging at first. On closer examination, the target definition counted the existence of extrema too easily, and the reconstructed signal incorporated future benchmark information. We discarded that result. A fresh study needs independently defined BTC swing events, chronological splits, plausible baselines, uncertainty intervals and a held-out evaluation. Whether TFPS consistently leads BTC extrema remains an open question.

I would rather leave an interesting question open than offer an answer that our evidence cannot support. A model can be useful for understanding the present while its ability to anticipate the future is still being investigated.

## 13. Troubleshooting and FAQs

**Why is my STATE line flat or intermittent on a five-minute chart?**  
The default analysis clock runs at one hour. The displayed series follows the model event gate, not each five-minute price move. Inspect FIXED/CHART in the dashboard and the feed timestamps.

**Why has the line or band disappeared?**  
Check the session and freshness information first. Expected full closure can hide the STATE line and envelope; no usable reference, disabled envelope, or a chart coarser than the model also suppresses the band. Unknown calendar dates receive a separate presentation treatment. The last qualified macro value may still be retained.

**Can I make the band appear sooner?**  
A shorter Composite extreme lookback requires fewer eligible observations, but changes the statistical reference and the frequency of extremes. Keeping the default preserves the intended behavior. More available chart history or a different chart resolution at the same model timeframe may address a history constraint without changing that reference definition.

**Why does coupling disappear on a four-hour chart?**  
The current evidence engine requires hourly coupling and a chart timeframe no greater than one hour. A 1h chart with FIXED 240 retains the four-hour macro perspective while enabling the hourly evidence calculation.

**Why does SPY or VIX have fewer pairs than DXY?**  
Their publication schedules differ, and intervals without exact BTC endpoints or with shortened/discontinuous source bars cannot enter the primary full-hour sample. The grid row describes measured source-time offsets, while gaps and short counters document exclusions.

**What is the difference between the chart instrument and BTC Reference Feed?**  
The chart is what you see and trade or observe. The reference feed supplies the BTC series used in historical IC and coupling comparisons. The default is CRYPTO:BTCUSD even if the price chart shows a perpetual contract. Changing the reference changes the question being measured.

**Why do the numbers differ after a reload or timeframe change?**  
Check the effective sources, available history, model/price timeframe, confirmation timestamps and whether a previous event was reconstructed differently. The indicator uses completed source observations, but full live-to-history equality is still an open verification scope.

**Does the IMPULSE histogram work in Bar Replay?**  
From v1.3.1, yes, in the tested configuration. Every confirmed bar — including the most recently confirmed bar while stepping through a replay — now evaluates its decision clock at its own bar close instead of the replay's wall clock, so freshness-driven events (and the IMPULSE histogram) behave as they do in normal history. The operator verified Bar Replay at 3×–10× with the histogram, STATE, adaptive band and Research dashboard all rendering. This is a configuration-specific observation; replay behaviour can still depend on your plan, chart and available data history.

**Why is the Pine Profiler faster now, and is the speed guaranteed?**  
v1.3.1 updates the IC and coupling correlations incrementally and reuses identical data requests, which removed the main per-bar re-scans. On the operator's account the profiler completed in under five seconds. That is a measurement on one plan, chart and data set, not a guarantee across every TradingView account or configuration.

**Can I use TFPS for ETH, gold or the Nasdaq?**  
The existing four orientations and reference are designed for Bitcoin. Different assets are interesting research possibilities, but they need their own factor selection, economic orientations and empirical validation. Replacing tickers alone does not establish a new model.

**What do circles and crosses tell me?**  
Circles describe unusual eligible IMPULSE values relative to their previous distribution; crosses describe opposing STATE momentum within an established extreme phase. Use them as invitations to examine the surrounding market conditions and price structure.

## 14. Reproducibility and further reading

If you would like to explore the calculations yourself, compare results or contribute a finding, I have included this chapter to help you get started. A good comparison begins with the version and the data that produced the readings.

For a comparison or bug report, note:

- the exact script version and, where accessible, source or release hash;
- chart instrument, effective factor feeds and BTC Reference Feed;
- chart, analysis and coupling timeframes, including fixed versus follow mode;
- relevant settings, chart history depth, data entitlement and session;
- UTC interval, event timestamps, mode of observation (live, historical, replay or synthetic);
- the observed values or behavior and what was expected.

The companion release documentation and validation material explain the methodology, provide representative fixtures, describe how to run tests, and connect the findings to the claims they support. Source access and external market-data redistribution follow the release licence and the data providers’ permissions. You can read the handbook without downloading any raw market history.

**Further reading:** [TradingView Pine Script documentation](https://www.tradingview.com/pine-script-docs/) · [Other timeframes and data](https://www.tradingview.com/pine-script-docs/concepts/other-timeframes-and-data/) · [Repainting](https://www.tradingview.com/pine-script-docs/concepts/repainting/).

### Research behind the macro model

Selected sources from the original TFPS research dossier, supplemented by relevant later studies:

- Nguyen, K. Q. (2022). *The correlation between the stock market and Bitcoin during COVID-19 and other uncertainty periods.* Finance Research Letters, 46, 102284. [DOI](https://doi.org/10.1016/j.frl.2021.102284). Equity relationships in different uncertainty regimes.
- Akyildirim, E., Corbet, S., Lucey, B., Sensoy, A., & Yarovaya, L. (2020). *The relationship between implied volatility and cryptocurrency returns.* Finance Research Letters, 33, 101212. [DOI](https://doi.org/10.1016/j.frl.2019.06.010). Volatility transmission and time-varying market stress.
- Al-Mansouri, E. (2025). *Bitcoin vs. the US Dollar: Unveiling Resilience Through Wavelet Analysis of Price Dynamics.* Journal of Risk and Financial Management, 18(5), 259. [DOI](https://doi.org/10.3390/jrfm18050259). Evidence of weaker, intermittent dollar coupling.
- Che, N. X., Copestake, A., Furceri, D., & Terracciano, T. (2023). *The Crypto Cycle and US Monetary Policy.* IMF Working Paper. [DOI](https://doi.org/10.5089/9798400245411.001). Crypto prices, equities and monetary-policy transmission through changing risk appetite.
- Drexler, A. H., Guettler, A., & Sun, A. (2026). *Crypto Is Coming of Age: The Case of Bitcoin's Rising Beta.* Federal Reserve Bank of Chicago Working Paper 2026-16. [Working paper](https://www.chicagofed.org/publications/working-papers/2026/2026-16). Published in August 2026; broad equity exposure and the limited evidence for a Treasury bond-return beta. A working paper rather than a final peer-reviewed journal article.
- Yang, M., & Wang, Y. (2026). *Scheduled FOMC statements and intraday macro event risk in cryptocurrency markets.* Finance Research Letters, 101, 110073. [DOI](https://doi.org/10.1016/j.frl.2026.110073). Hourly BTC/ETH observations around 41 scheduled FOMC releases; evidence of heightened post-announcement absolute price movements and trading activity, not directional forecasting.

These studies address individual relationships or market mechanisms rather than the complete TFPS calculation. The technical tests in Chapter 12 address the product implementation separately.

### Research behind the visual language

- Bazley, W. J., Cronqvist, H., & Mormann, M. (2021). *Visual Finance: The Pervasive Effects of Red on Investor Behavior.* Management Science, 67(9), 5616–5641. [https://doi.org/10.1287/mnsc.2020.3747](https://doi.org/10.1287/mnsc.2020.3747). Primary peer-reviewed behavioural evidence.
- American Society for Cell Biology (ASCB). *How to make scientific figures accessible to readers with color-blindness.* [Accessibility guidance](https://www.ascb.org/diversity-equity-and-inclusion/how-to-make-scientific-figures-accessible-to-readers-with-color-blindness/).
- Muth, L. C. (2020). *What to consider when visualizing data for colorblind readers.* Datawrapper. [Practical visualization guidance](https://www.datawrapper.de/blog/colorblindness-part2).
- Ontario Securities Commission & Behavioural Insights Team (2024). *Digital Engagement Practices: Dark Patterns in Retail Investing.* [Research report](https://www.osc.ca/sites/default/files/2024-02/inv-research_20240223_dark-patterns.pdf). Broader context on the potential behavioural effects of retail investing interfaces.

### A final thought

The question that led to TFPS remains an interesting one: how much does Wall Street influence Bitcoin, and under which market conditions does that relationship become stronger or weaker? These relationships evolve over time, and their disagreements are often as informative as their agreements.

I hope this handbook gives you the means to examine that question on your own chart, understand the calculations behind the readings and pursue your own observations. There is still much to investigate about the interplay between traditional finance and Bitcoin.

Enjoy exploring the chart.

---

**Jorge Steffen · ayana aiLab**  
Copyright © 2026. TFPS — TradFi Pressure Score.

*Educational and research material. Market analysis involves uncertainty; trading can result in substantial losses.*
