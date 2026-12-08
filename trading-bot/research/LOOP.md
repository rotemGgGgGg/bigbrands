# Research loop - the rules Claude follows, hour after hour, without stopping to ask

Start (on the PC, in `C:\Users\User\bigbrands\trading-bot\research`):
```
claude
/loop follow LOOP.md
```
State lives in `loop/STATE.md` (queue, done, best so far). Results go to `loop/RESULTS.md`. Every round is committed.

## The cycle (one round = one idea)
1. **Read** `loop/STATE.md`. Take the first idea in the QUEUE. If the queue is empty, go to step 7.
2. **Market**: the idea names its market. Only markets with data on disk (`DATA.md`, `edge-data/`). Check the data loads
   and its date range before writing the test.
3. **Write the idea down BEFORE any number is seen** - in `loop/RESULTS.md` under a new `## Round N` header:
   hypothesis (why it should work, in one line), the rule, at most 12 variants, the gates below, the sister market.
   This text is never edited after the run.
4. **Build** one script `loop/rN_<name>.py`, check it on synthetic or partial data first (does it run, are trades sane),
   then run it on the full data. Max 30 minutes a run; longer -> cut the grid, never the gates.
5. **Judge** with the fixed gates. Write the numbers and ONE verdict: DEAD / LEAD / CANDIDATE. Update STATE.md.
   Commit + push (`git add loop/ && git commit -m "loop round N: <name> -> <verdict>" && git push`).
6. Go back to 1.
7. **Empty queue**: write 5 new ideas into the QUEUE (native to their market: session flows, fixings, carry, term
   structure, calendar, documented anomalies from papers - not US-index intraday rules copied elsewhere), then go to 1.

## Gates (fixed, never loosened, never re-chosen after a run)
- CHOOSE on 2012-2019 (or the first 60 % of the data if shorter). JUDGE once on 2020-2026. Never the other way round.
- JUDGE pass: average after realistic costs > 0, t >= 2, positive in both 2020-22 and 2023-26.
- Random-side twins: the real result beats the 95th percentile of 200 coin-flip-side twins on the same entries.
- Placebo: the same rule at 20 random times / levels; the real one beats >= 90 % of them.
- SISTER MARKET (never looked at while choosing): ES for NQ, silver for gold, EURJPY for USDJPY, etc. Same rule, same
  parameters: t >= 1.5 and the same sign.
- Costs: NQ 1.0 pt, ES 0.5 pt, gold 0.4 $, FX 1 pip round trip, unless the market file says otherwise.
- Stops smaller than the 1-minute bar range are NOT judged on 1-minute bars (round 49 lesson).
- Multiple testing: STATE.md counts every variant ever tested. A CANDIDATE needs all gates above, not just t >= 2.

Verdicts: **DEAD** fails the judge period. **LEAD** passes the judge but fails twins / placebo / sister. **CANDIDATE**
passes everything -> also run the book test (does it raise The Algo's Sharpe in 2012-22, 2023-24 and 2025-26 at the same
vol, costs x2 still higher, bootstrap >= 90 %).

## When to stop and tell the user
- A CANDIDATE passes the book test -> stop the loop, write a /rotem summary at the top of STATE.md.
- Every 10 rounds -> a short /rotem summary line in STATE.md (rounds, DEAD / LEAD / CANDIDATE counts).
- Something is broken that needs the user (data missing, a download refused, disk full) -> stop and say exactly what.

## Never
Fabricate a number. Edit a round's pre-registration after the run. Re-run a DEAD idea with new parameters and call it
new. Trade, connect to a broker, or change The Algo / Edge Lab files - the loop only researches.
