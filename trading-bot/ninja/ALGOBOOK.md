# AlgoBook - The Algo v2 on a NinjaTrader demo (Sim101)

Goal of the first month (user, 11 Dec 2026): every entry matches the research rule and everything runs smoothly. Results are
judged by the backtest; this run checks the plumbing.

What runs where: the 7 NQ legs (RDM, NB, ASIAVXN, R31, R40, R54, R58) on one MNQ chart, one strategy instance per leg.
Gotobi (USDJPY / EURJPY / GBPJPY) is not on CME through Tradovate - it stays out of NinjaTrader for now.

## One-time setup
1. `git pull`, then `python research\lab\algo_sizes.py 50000 normal` -> the contracts for each leg (copy the table).
2. NinjaTrader 8 -> Connections -> Tradovate (the same login Flow uses) for live data. Orders go to **Sim101**.
3. New -> NinjaScript Editor -> Strategies (right-click) -> New Strategy -> name `AlgoBook` -> replace all the text with
   `ninja/AlgoBook.cs` -> F5. No errors at the bottom = compiled.
4. New chart: **MNQ 03-27** (the front month since the December roll), **1 Minute**, Trading hours
   **CME US Index Futures ETH**, Days to load **60** (R31 / R40 need 21 sessions, NB 14).
5. Chart -> Strategies -> add **AlgoBook 7 times**, one per Leg: set Leg, Contracts (from step 1), Account **Sim101**,
   Enabled. Control Center -> Strategies tab: all 7 green.
6. The PC stays on and NinjaTrader connected **Sunday 18:00 -> Friday 17:00 New York** (01:00 Monday -> 00:00 Saturday
   Israel): ASIAVXN trades 18:00-03:00 and R58 / R54 hold overnight. Windows: power plan "never sleep".

## Every day
- New -> NinjaScript Output: each leg prints its decision (why it traded or not; ASIAVXN prints the VXN date it used -
  "STALE" means today's VXN close was not out by 16:59 and yesterday's was used).
- Every fill is appended to `Documents\NinjaTrader 8\algobook_journal.csv`.
- Once a week: commit and push that journal (`git add` a copy under `trading-bot/ninja/journal/`), and I check every entry
  against the rule.

## Before the live month - replay check
Strategy Analyzer -> AlgoBook, each Leg, MNQ 1 Minute, 2026-01-01 .. today -> Trades tab -> export. Compare the entry days
and sides with `research\lab\algo_research_trades.csv` (written by algo_sizes.py). Target: >= 95 % of the leg-days match.

## Known differences from the research (small, by design)
- RDM stop: NinjaTrader's 1 % stop from the fill price (research: from the 09:44 close; the same within a tick or two).
- ASIAVXN: the order is sent at the 16:59 close and fills at the 18:00 reopen on Sim101. A live broker may reject orders
  sent while the market is closed - check before real money.
- Holidays: only full closures are listed (parameter "Market holidays"); add the 2027 ones as CME publishes them.
- Contract roll: NinjaTrader does not move a running strategy to the next contract. Around 11 Mar 2027 switch the chart to
  MNQ 06-27 when no leg is in a trade, and re-enable the 7 instances.
