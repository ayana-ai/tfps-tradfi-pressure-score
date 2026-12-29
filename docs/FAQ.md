# TFPS — Frequently asked questions

## Reading the chart

**What is the difference between STATE and IMPULSE?**  
STATE is the prevailing macro balance. IMPULSE describes the changes in that balance. A negative STATE with positive IMPULSE is a useful combination to recognize: headwinds may be easing.

**What does a circle mean?**  
A new, eligible IMPULSE lies outside the range calculated from earlier observations. A cross instead concerns the exhaustion of a previously established STATE regime. Both help you explore unusual macro conditions.

**Why is my adaptive band missing?**  
The band needs 100 eligible model observations with the default lookback. Longer fixed timeframes need more chart history; a 5m chart with fixed 4h may need about a month of history. Check the visibility option and the IMPULSE tooltip. The band is also hidden when no source is current or expected to publish.

**Can TFPS forecast Bitcoin price?**  
It helps describe the macro environment and historical relationships. Predictive performance has not been established by an independent out-of-sample test.

## Data and timeframes

**Why does COUPLING show UNAVAILABLE?**  
Hourly coupling requires a coupling timeframe of 1h and chart timeframe of 1h or below. The macro model can still operate at a supported longer analysis timeframe.

**Why do I sometimes see `n<30`?**  
The module needs at least 30 valid matched pairs before reporting a factor correlation. Limited history or missing matching intervals can reduce the count.

**What does EXP mean?**  
The source is expected to be stale given its modeled schedule. LATE means an update was expected but has not arrived within tolerance.

**Why does the calendar say UNKNOWN_CALENDAR?**  
The explicit holiday calendar covers 2026–2027. Regular weekly weekends can still be recognized outside that range, but uncovered weekday holidays cannot be confirmed from the table.

**Can I select other feeds?**  
Yes. Provider-specific history and sessions can change the results. The BTC Reference Feed determines the benchmark used in coupling and IC independently of your chart symbol.

## Research and code

**Where do the prior weights come from?**  
The 35/20/30/15 priors are working assumptions informed by reported screening of 2020–2025 correlations. Their original calibration has not been independently recovered.

**Is the indicator non-repainting?**  
The model uses confirmed source observations. Earlier historical reload checks passed; a complete live-to-history comparison is still outstanding. See the [realtime scope](../validation/realtime_reload/DISCLOSURE.md).

**Can I reproduce the tests?**  
Yes. Start with the [verification report](../validation/VALIDATION_REPORT_1.3.md) and [test instructions](../validation/README.md). The offline tests use synthetic fixtures. TradingView compile and runtime behavior require separate checks; the author confirmed compilation and chart rendering of the final source.

**Is the source available?**  
Yes, the [Pine source](../src/TFPS_TradFi_Pressure_Score.pine) is provided here under [Apache-2.0](../LICENSE). The existing TradingView publication retains its protected-source format for continuity with the original publication.
