# NoiseBandProp - the noise band on a Lucid account (NinjaTrader 8)

```
Lucid (Tradovate login) -> NinjaTrader 8 -> NoiseBandProp strategy on an MNQ 1-minute chart -> market orders on Lucid
```
Rule, numbers and checks: `research/prop/RESULTS.md` rounds 64-67 (same rule as `research/prop/nb_prop.py`).
Account: **Lucid Flex 25K, 1 MNQ, hard stop 40 pts, flat 15:55 New York** (not Pro - its consistency rule blocks payouts).

## One-time setup
1. NinjaTrader 8 -> Connections -> Tradovate with the Lucid login (the same connection Flow uses).
2. New -> NinjaScript Editor -> Strategies (right-click) -> New Strategy -> name `NoiseBandProp` -> replace all text with
   `NoiseBandProp.cs` -> F5 (compile). No errors at the bottom = done.
3. New chart: **MNQ** front month, **1 Minute**, Days to load **30** (the band needs 14 full sessions).
4. Chart -> Strategies -> NoiseBandProp -> Account = **Sim101 first** (paper), Contracts 1, Hard stop 40, Lookback 14 -> Enabled.
5. Control Center -> Strategies tab: the strategy is green when it runs. NinjaScript Output prints every half-hour decision.

## Every trading day
NinjaTrader must be connected and running from 16:25 to 23:00 Israel time (09:25-16:00 New York).
The strategy decides on the close of the bars ending 10:00, 10:30 ... 15:30 New York and sends a market order at once
(~1-2 s). Flat at 15:55 New York at the latest.

## Live test plan (fixed before it starts)
1. 2 weeks on Sim101 with live data: compare every decision with the research engine (send me the Output lines).
2. Then ONE Lucid Flex 25K ($68), 1 MNQ. Log each fill vs the bar's open.
3. Stop after 40 trades if: average slippage > 0.5 pt per side, or the average trade is negative.

Notes: half-day sessions (no 16:00 bar) are not stored as noise days - the same as the research data.
Lucid human support (19 Dec 2026): execution must be MANUAL - this strategy may NOT place orders on a Lucid account.
On Lucid use it on Sim101 as a signal only and click the orders yourself (a copier to your own accounts is allowed).
See research/pipe/LUCID_RULES.md.
