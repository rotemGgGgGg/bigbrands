# Research loop - the rules Claude follows, hour after hour, without stopping to ask

Start (on the PC, in `C:\Users\User\bigbrands\trading-bot\research`):
```
claude
/loop follow LOOP.md
```
State lives in `loop/STATE.md` (queue, done, best so far). Results go to `loop/RESULTS.md`. Every round is committed.

## The cycle (one round = one idea)
1. **Read** `loop/STATE.md` (run `git pull` first - the user may have changed the queue). Respect its FOCUS and PIVOT RULE.
   Take the first idea in the QUEUE. If the queue is empty, go to step 7.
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
7. **Empty queue**: write 5 new ideas into the QUEUE, then go to 1. Every new idea must pass the IDEA RULES first.

## Idea rules (the user: "creative and smart, not things already tried")
A new idea is allowed only if ALL four are true - write the four answers into its pre-registration:
- **Not textbook.** Not a known retail / book pattern (opening range, IB, 80 % rule, NR7, VWAP bands, POC magnets, fib
  levels, kill zones, ICT, candle-size rules, gap fades) and not on the dead list (prop/RESULTS.md, loop/RESULTS.md,
  multi/RESULTS.md, creative/RESULTS.md, lab/build.py status DEAD).
- **A mechanism.** One sentence: who is FORCED (or paid) to trade at that time / price, and why they cannot avoid it -
  rebalancing, hedging, fixings, index / roll / expiry flows, margin, mandates. "Price tends to..." is not a mechanism.
- **An edge in information.** It uses something most traders do not combine: our AVP ladder, cross-market data (ES vs
  NQ, FX vs index), volume at a specific minute-of-day, our own failure database, calendar mechanics.
- **Falsifiable control.** A control (T4) that should be ~0 if the mechanism is real.
EXCEPTION - SETUP LAB: the user's multi-step setups (level -> time -> trigger, e.g. POC touch -> IFVG) are allowed even
when they use textbook pieces, IF every step is defined mechanically before the run and the control is the same setup
on a moved (placebo) level. A setup that works as well on the fake level is DEAD, whatever its t.
Prefer ideas that would still make sense if explained to a market maker. Fewer, better ideas beat many quick ones.

## Gates = THE RDM STANDARD (`loop/battery.py`, never loosened, never re-chosen after a run)
Every idea is judged by the same checks that made RDM live. The script only has to provide
`make(data="main"|"sister", cost_mult, late, control)` -> trades `(date, gross_return, cost)`; then `battery.run(...)`.
  T1 significant    t >= 3 over all years AND sign-shuffle p < 0.01 (RDM live: t 3.07, p 0.001)
  T2 every year     >= 70 % of years positive (RDM live 12/15; 15/15 without the stop)
  T3 out of sample  settings chosen on 2012-19 only; positive in 2012-19 AND 2020-26 with t >= 1.75 in 2020-26
                    (was 2; RDM itself is 1.80 - fixed in round 0, the calibration)
  T4 control        the same trade when the signal says NO earns < half (RDM on AGREE days: -0.2 bp)
  T5 sister market  same rule, same settings: same sign, t >= 1.5 (RDM: ES +3.2 bp, t 2.0)
  T6 execution      costs x2 still > 0 AND every fill 1 minute late still > 0
  T7 luck           bootstrap 5th pct > 0 AND > 0 without the best year
Verdict: DEAD (T1 or T3 fails) / LEAD (T1 + T3 pass, another fails) / CANDIDATE (all seven pass).
Costs: NQ 1.0 pt, ES 0.5 pt, gold 0.4 $, FX 1 pip round trip. Stops smaller than the 1-min bar range are not judged on
1-min bars (round 49). At most 12 variants per idea, chosen on 2012-19; only the chosen one goes to the battery.

## Talking in the terminal
The Windows console prints Hebrew backwards. Everything printed in the terminal (round summaries, tables) is in ENGLISH,
short: one line per round - `round N <idea>: <verdict> | t | avg bp | why`. Hebrew only inside files (STATE.md / RESULTS.md).

## Scope and stopping (user, 08.12.2026): NQ ONLY, NEVER STOP
- Market: NQ only. ES is used only as the sister market (T5). No other market, no pivot.
- The loop does not stop on its own. Not for a dry spell, not for an empty queue (write 5 new NQ ideas under the idea
  rules and go on), not for missing data (move the idea to PARKED with the reason and take the next one).
- A CANDIDATE (all seven checks) -> write a /rotem summary at the top of STATE.md, send a push notification, and KEEP
  GOING with the next idea.
- Every 10 rounds -> a short /rotem summary line in STATE.md.
- It stops only when the user says stop.

## Never
Fabricate a number. Edit a round's pre-registration after the run. Re-run a DEAD idea with new parameters and call it
new. Trade, connect to a broker, or change The Algo / Edge Lab files - the loop only researches.
