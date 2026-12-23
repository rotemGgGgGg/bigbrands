# Flow - your own order-flow chart (Deepcharts-style) on the Lucid data feed

```
Lucid (Tradovate login) -> NinjaTrader 8 (in the background) -> FlowBridge indicator -> ws://127.0.0.1:8765
-> Edge Lab "Flow" page (http://localhost:3007/#flow)
```
Display only - no orders. Lucid confirmed (Dec 2026) that a local display app fed by NinjaTrader is allowed.

## One-time setup
1. NinjaTrader 8 -> Connections -> add Tradovate with the login from the Lucid dashboard -> connect.
2. New -> NinjaScript Editor -> Indicators (right-click) -> New Indicator -> name `FlowBridge` -> replace all text
   with `FlowBridge.cs` from this folder -> press F5 (compile). No errors at the bottom = done.
3. Open an NQ chart, 1 Minute. Data Series settings -> **Tick Replay: ON** (needed for footprint / bubbles / ladder of
   the past) -> Days to load **5**. FlowBridge keeps only the last **24 h of trades** ("Tick history (hours)") and sends
   the older days as plain 1-minute candles ("Candle history (days)", 20) - fast to load, history to scroll back.
4. Chart -> Indicators -> FlowBridge -> OK. The NinjaScript Output window prints `FlowBridge: listening on ws://127.0.0.1:8765`.

## Every day
Start NinjaTrader (the chart with FlowBridge), then Edge Lab, then open **Flow** in the menu -> it connects by itself.
`Demo` = random data to try the page without NinjaTrader.

## The page (defaults = the video's Deepcharts settings)
| Tool | Setting |
|---|---|
| Big Trades | aggregate trades (same time + side), filter min 30, max none, std dev 2.5, size 5-10, opacity 10-40 %, circle, text on, green ask / red bid |
| Volume Profile | button `Profile`, drag across bars. Delta + total volume, tick grouping 1, value area 68 %, POC magenta, outside VA yellow, VA lines teal, valleys (LVN) sensitivity 40 excluding high/low, VWAP yellow dashed |
| Daily VP | today's RTH profile on the right |
| Risk | risk $ (default 300), execute on MNQ or NQ, `Set entry` / `Set stop` then click the chart -> contracts, 1R/2R/3R |
| DOM | 10 levels each side (live only) |
Mouse: wheel = zoom, drag = scroll back, drag the price axis = stretch, double-click = back to live. `Settings` changes
everything (saved in the browser); `Video defaults` restores them.

Not built (yet): the liquidity heatmap (Deep DOM / Bookmap).

## Speed (22 Dec 2026 rework)
Measured with `edge-lab/test/flow_perf_test.js` (20 days of candles + 600k trades = one NQ day, then 160 trades/s live with
footprint, VWAP + bands, daily profile, ladder, bubbles and CVD all on): history loads in under 1 s, the page never freezes
more than ~0.2 s while it loads, live 44 fps headless (JS ~10 % of the time; the rest is canvas painting). What changed:
- every bar change is logged, so candles / footprints / CVD / VWAP redo only the minutes that changed (before: the whole
  history on every trade, every frame); profile, ladder, AVP and script indicators refresh 4x a second;
- data is handled a slice per frame, so a big history never locks the page; a reconnect replaces the data (no double volume);
- FlowBridge keeps trades by time (24 h), sends them as compact arrays (half the bytes), candles for older days, and a new
  client gets the history and then the live trades with no gap.

## Speed (live account)
Measured with a fake bridge (1.2 M trades backlog, 400 trades/s live): trade → parsed in the page p50 1 ms, p95 ≈ 30 ms;
the chart redraws every frame. What sets the delay:
- **FlowBridge sends at once.** "Batch window (ms)" = 0 (default since Dec 2026): every trade / book change wakes the
  sender immediately (no 50 ms timer). An old FlowBridge on a chart keeps its saved value - remove and re-add it, or set 0.
- **Open Flow from the local Edge Lab** (`http://localhost:3007/flow/`), not the published page: the browser then talks to
  NinjaTrader with no extra permission prompt.
- **Orbs** cost a few ms per frame on weak graphics: Settings → Interface → Show orbs off = fastest chart.
- **The feed itself** (Lucid → Rithmic/Tradovate → NinjaTrader) is the rest; Flow adds nothing on top of what NT shows.

## Live orders (23 Dec 2026) - off until you turn them on
FlowBridge settings → **Orders**: `Trading enabled` (off), `Allowed accounts` (default `Sim101` only), `Max contracts per order` (10).
In Flow: pick the account → **ARM** (asks to confirm, never saved) → BUY / SELL send a bracket: entry market (or limit with
`Buy @ click`), stop = your Stop pts and target = Stop × R:R **from the fill price**. Stop and target are real NinjaTrader
orders (OCO) - they stay if Flow closes. Drag the SL / TP lines on the chart to move them; `Close` per trade, `Flatten` for
the account. FlowBridge re-checks every command (account, symbol of this chart's index, size, stop / target side) and
flattens a trade whose stop is rejected. Test: `edge-lab/test/flow_orders_test.js` (fake bridge). Use Sim101 first.

**Risk and management (23 Dec 2026):** `Daily loss limit $` in FlowBridge (default 300; Flow's "Max loss" can only make it
tighter): realized + open P&L of the account at or below it → that index is flattened and new orders are refused until
18:00 New York (Flow shows LOCKED). Per open trade: **BE** (stop to entry), **Trail** (stop follows at your Stop pts,
runs inside NinjaTrader), **½ out** (half at market, stop / target resized), and **Auto BE 1R** (stop to entry once the
trade is +1R). All of it runs in FlowBridge, so it keeps working with Flow closed.
