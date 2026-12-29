# TFPS — Timeframes and Confirmation

## Model timeframe vs. chart timeframe

TFPS separates two timeframes:

- **Chart timeframe** — the resolution of the BTC chart you are viewing
  (e.g. 5m, 15m, 1h).
- **Model timeframe** — how often TFPS samples the four macro feeds.

By default the model timeframe is a **fixed 60 minutes**, independent of the
chart's display resolution. This keeps a consistent macro view whether you
watch Bitcoin on a 5m, 15m, or 1h chart.

Two modes (input `Follow chart timeframe`):

| Mode | Behavior |
|------|----------|
| **Fixed (default)** | Model samples every 60 min regardless of chart TF |
| **Follow chart** | Model uses the chart's timeframe |

> The analysis timeframe should not be shorter than the chart timeframe. If the
> chart TF exceeds the model TF, the indicator shows an "UNSUPPORTED" warning
> label.

## Confirmed-bar semantics

TFPS reads **confirmed** observations only:

- Source requests use `[1]` references, i.e. the **last completed** source bar,
  never the still-forming bar.
- Model events fire on `timeframe.change(model_tf)` **and**
  `barstate.isconfirmed`.
- On lower-timeframe charts, a model-period boundary and a source update can
  arrive on different bars. A **pending-event** mechanism holds a model event
  until a valid pair is inserted, preventing a timing mismatch from starving
  the IC history.

## Decision clock and Bar Replay

Each observation is evaluated against a **decision clock**. In v1.3.1 every
*confirmed* chart bar — including the most recently confirmed bar, such as the
bar you land on while stepping through Bar Replay — uses its own `time_close`
as the decision clock. Wall time (`timenow`) is used only for the still-open
live preview bar. The coupling freshness header uses the same decision clock.

This keeps replayed events independent of the date the replay happens to be run
on: a confirmed historical bar no longer evaluates its feed freshness against
the replay's execution timestamp. It is a time-semantics correction, so
freshness-driven model events (IMPULSE admission, the adaptive band, momentum
and reliability) follow the bar's own close during replay. Consumed source
observations still never manufacture new synthetic impulses, and weekend,
holiday and data-gap behaviour is unchanged.

## Why confirmation matters (and its limits)

Confirmation guards against acting on incomplete bars. However:

- **Historical reload persistence is confirmed**, but **realtime-to-history
  non-repainting is NOT_FULLY_ESTABLISHED** (see
  `validation/realtime_reload/`). Realtime observations may differ from
  subsequently reconstructed history. See the [realtime verification scope](../validation/realtime_reload/DISCLOSURE.md).

## Timeframe parity evidence

Multi-timeframe parity (BTC 5m / 15m / 1h chart vs. the 1h TFPS model) is
summarized in the [archived parity measurements](../validation/timeframe_parity/README.md). Historical replay parity compares finalized observations; independently demonstrated realtime stability requires a separate live-session test.

## Coupling timeframe

The coupling module uses its own confirmed **hourly** interval (default 60 min),
independent of the display timeframe. It pairs exact absolute time intervals
using BTC 5m endpoint reconstruction. The current coupling method has been
verified using 1-hour observations. A coupling timeframe other than 60 minutes, or a chart above 1h, produces UNAVAILABLE for this module. The model timeframe remains independently configurable.
