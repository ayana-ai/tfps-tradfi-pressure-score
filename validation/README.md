# Explore the evidence

Start with the [quantitative verification report](VALIDATION_REPORT_1.3.md). It connects the indicator's behavior to tests and observations, including the author's final TradingView check.

## Run the checks yourself

From the repository root, install the test dependency once:

```bash
python -m pip install pytest==8.3.4
python scripts/reproduce_validation.py
```

Or run the individual checks:

```bash
python scripts/verify_release.py
python scripts/audit_public_files.py
python -m pytest tests/ validation/ -q
```

The final public suite contains 135 tests. The direct golden-oracle runner reports 3,148 individual passing assertions (included in the oracle coverage, not additional market experiments).

These checks use synthetic inputs and do not require market data or network access after installation. Python tests check the reference implementations and contracts; they are not a Pine compiler.

## Choose a question

| Question | Where to explore |
|---|---|
| Do source returns and Bitcoin returns cover the same intervals? | [Golden oracle](golden_oracle/README.md) |
| What happens with gaps, inverted relationships and small samples? | [Coupling reference and synthetic fixtures](coupling_parity/README.md) |
| Does WHY account for changes in STATE? | [WHY identity](why_identity/README.md) |
| How are holidays and delayed feeds handled? | [Session/calendar cases](session_calendar/README.md) |
| Is the hourly result consistent across chart timeframes? | [Historical parity summary](timeframe_parity/README.md) |
| What is the scope of realtime verification? | [Realtime and reload evidence](realtime_reload/DISCLOSURE.md) |
| What exactly ran in TradingView? | [Final compile/render observation](realtime_reload/final-tradingview-render.webp) |

## Reading the results

Synthetic checks, archived real-chart measurements and the manual TradingView check answer different questions. The archived results are summaries, without redistributing the underlying vendor exports. An early leading-extrema study was withdrawn because of target-definition and timing problems. Its hypothesis remains open; likewise a complete live-to-history non-repainting comparison has not yet been established.
