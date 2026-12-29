# TFPS — TradFi Pressure Score

Between 2020 and 2025, financial institutions became increasingly involved in Bitcoin. That raised a question I wanted to explore on my own charts: **How much influence does Wall Street have on the price of Bitcoin?**

TFPS brings four traditional-market perspectives into the Bitcoin chart: equity risk appetite (SPY), market stress (VIX), US dollar strength (DXY) and Treasury yields (US10Y). It helps you see how the modeled macro backdrop is evolving and how closely these markets have moved with BTC over matching intervals.

![TFPS on a Bitcoin chart with the Research dashboard](docs/assets/charts/01-research-dark.webp)

## Reading TFPS

| Reading | Question it helps answer |
|---|---|
| **STATE** | Are macro conditions supportive, neutral or a headwind? |
| **IMPULSE** | How strongly is that pressure changing? |
| **COUPLING** | How closely have Bitcoin and the four traditional markets moved together? |
| **REL and WHY** | How much evidence is available, and what contributed to the last change in STATE? |

A headwind can be easing while STATE is still negative. A positive IMPULSE in that situation tells a different story from a positive STATE. The blue and amber line, gray histogram, adaptive range and circles help distinguish those situations at a glance.

## Quick start

1. Open a Bitcoin chart in TradingView, preferably 5m, 15m or 1h. Use the [original TFPS publication](https://www.tradingview.com/script/pspYeVd7-ayana-TFPS-TradFi-Pressure-Score/) or load the [Pine Script v6 source](src/TFPS_TradFi_Pressure_Score.pine) in the Pine Editor, save it and add it to the chart.
2. Start with **Fixed 1 hour** and **STANDARD**. Leave *Follow chart timeframe* off to keep the macro model at 1h when changing chart resolution.
3. Keep the four prior weights (35 / 20 / 30 / 15) and the BTC Reference Feed at their defaults while getting familiar with the readings.
4. Look at STATE first, then IMPULSE and the range around its bars. Read COUPLING together with its sample count and coverage, and the feed badges alongside REL.

The adaptive IMPULSE band appears after enough eligible observations have accumulated (100 by default). For longer analysis timeframes it needs more history. COUPLING uses hourly intervals and requires a chart timeframe of 1h or below; STATE and IMPULSE can still be used with longer supported analysis timeframes.

## Choose your own route through the documentation

| If you want to… | Read |
|---|---|
| Get comfortable with the indicator | [Illustrated handbook](docs/USER_GUIDE.md) — a practical tour, examples from the chart, and an explanation of the visual language |
| Read offline | [Standalone HTML handbook](docs/TFPS_Handbook_v1.3_Illustrated_Second_Edition.html) — download the file and open it in your browser |
| Look something up | [Dashboard reference](docs/DASHBOARD_REFERENCE.md), [Timeframes](docs/TIMEFRAMES_AND_CONFIRMATION.md), [Data sources](docs/DATA_SOURCES.md), [FAQ](docs/FAQ.md) |
| Understand the mathematics | [Methodology](docs/METHODOLOGY.md) and handbook chapter 10 |
| Examine the evidence yourself | [Quantitative verification report](validation/VALIDATION_REPORT_1.3.1.md), [Reproduce the checks](validation/README.md), [Limitations](docs/LIMITATIONS.md) |
| Understand the update | [Release notes](releases/RELEASE_NOTES.md) and [Changelog](CHANGELOG.md) |
| Suggest an improvement | [Contributing](CONTRIBUTING.md) |

## The four perspectives

| Factor | Default feed | Modeled orientation |
|---|---|---|
| SPY | `AMEX:SPY` | Rising equity prices → support |
| VIX | `CBOE:VIX` | Rising expected volatility → headwinds |
| DXY | `TVC:DXY` | Stronger dollar → headwinds |
| US10Y | `TVC:US10Y` | Rising yields → headwinds |

The BTC Reference Feed defaults to `CRYPTO:BTCUSD` and is separate from the chart instrument. Rolling median/IQR normalization puts different observations on a common scale. Adaptive weights combine the four perspectives, and the bounded STATE and IMPULSE scores make them easier to compare. The orientations are modeling assumptions; observed relationships may change.

## Why this version matters

In the earlier TFPS I simplified different market sessions using the NYSE clock. I underestimated the differences, and I owe users of that version an apology. This version takes the asynchronous source clocks seriously: it distinguishes scheduled closures from late data, uses each newly confirmed return once, and matches BTC and TradFi returns by their actual interval boundaries. The WHY ledger reconciles the change in STATE, and the adaptive band uses earlier eligible impulses to recognize unusually large new observations.

The source and the deterministic offline checks are included here so that you can explore how those improvements work. The author also confirmed the final source compiles and renders in TradingView. The [verification report](validation/VALIDATION_REPORT_1.3.md) distinguishes those observations from historical research and remaining questions. COUPLING measures association, not the causal share of a BTC price movement; no out-of-sample forecasting or trading performance is established.

## Author and license

Developed by **Jorge Steffen** | ayana aiLab, with Qwen4 local and Sol for analysis and testing.

**Public home:** [github.com/ayana-ai/tfps-tradfi-pressure-score](https://github.com/ayana-ai/tfps-tradfi-pressure-score) — the maintained open-source repository of TFPS, owned by the ayana.ai account `ayana-ai` (verified 2026-12-29). Current release: [v1.3.1](https://github.com/ayana-ai/tfps-tradfi-pressure-score/releases/tag/v1.3.1) (2026-12-29) — performance and Bar Replay update.

The complete Pine source and accompanying software are available under the [Apache License 2.0](LICENSE). The original TradingView publication uses its existing protected-source format; the code is available here for inspection and reuse.

Public contact: ayana.ai@proton.me · [Notice](NOTICE) · [Citation](CITATION.cff)

Enjoy exploring the chart.
