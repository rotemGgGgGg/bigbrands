# Prop Hunt - results

Goal: high win rate, one loss <= ~4 wins, an edge above the coin line (win rate > L/(L+1)) on 2020-26.

## Run 1 (04.12.2026, NQ 2011-26, hunt.py)
All 10 setups fail on 2020-26. None beats the coin line; none beats the same minutes with a random side by a margin.
Closest to zero: vwap_pullback (TP30 L3: 74.7% vs coin 75%, avg -0.005 TP), bot_fade (TP30 L2: avg -0.002).
Every chosen config was the largest target (30 pts) - bigger targets only dilute the fixed cost.

## Prop account sim (botnq/fp_prop.py, Lucid Pro 25K funded rules, every start day = one account)
BOT NQ style, chosen on 2020-23, judged on 2024-26: payout in 24% of accounts, blown 89%, +$260 net per FUNDED account.
Placebo - same days / windows / size, random minute and side: +$318 mean (range -87..864), random >= real in 40%.
-> the money comes from the account structure (loss capped at the fee, one payout before the blow-up), not from the
   setup. Not counted yet: the evaluation (pass rate x price) - needs the eval rules.

## Round 2 (04.12.2026, hunt2.py, 2020-26 real points, chosen on 2020-22, judged on 2023-26)
12 setups x target 5-30 x loss 2-5 wins x 2-10 MNQ, Lucid business sim (one-trade eval, repeated payouts).
- Raw edge on 2023-26: best vwap_pullback TP20 L2 +1.1 pts over coin, t 0.19 - noise. Nothing else above the line.
  The two new high-win-rate setups (VWAP 2-sigma fade, failed-break fade) are not in the top 10.
- $ per $81: the top 8 from 2020-22 (+$145..+$193) fall to -$25..+$40 on 2023-26, and the random-entry placebo of the
  same configs lands at -$45..+$143. Nothing beats random.
- One-trade eval passes 36-48% of the time, the coin rate for +31.25 / -25 pts (44%): no setup improves the eval.
Reading: 12 simple time / level setups on NQ intraday are at the coin line. Next: stop guessing setups; map the
conditions (edgemap.py) and look for any cell above the coin line that holds out of sample.

## Round 3 - edge map (edgemap.py, 253,470 samples, 1,785 sessions 2020-26)
2,672 condition cells (side x 1-2 of: VWAP z, 30-min momentum, position in day range, vol vs yesterday, gap, hour),
TP 10/20 x L 3/4. Only 185 cells (7%) are above the coin line on 2020-22 at all; of those, 26% stay above on 2023-26
(below the 50% of pure noise). Best 2020-22 cell: +4.7 pts -> -0.3 on 2023-26. The 18 cells > +2 pts: mean 2023-26
edge -0.5 pts. On these conditions, NQ's 'target before stop' odds are the coin's, everywhere.

## Round 4 - every Edge Lab entry with prop exits (rework.py)
RDM (2,000 signals) + the 12 setups, TP 5-30 x L 2-5 x 2-10 MNQ. AVP, AVP-eq, SP skipped: their data files are not on the
PC (duka/USATECHIDXUSD.npz, avp_eq_data.pkl, sp_trades_A/B.csv).
RDM with prop exits on 2023-26: TP20 L2 66.0% vs coin 66.7%, TP20 L3 74.2% vs 75% - just under the line. Its edge
lives in the hold to 15:55; a small fixed target cuts it off. Business sim: same picture as round 2 (placebo matches).
Four rounds: ~25 entries and 2,672 condition cells - 'small target, far stop' on NQ intraday sits at the coin line.

## Round 5a - edge map on more markets / sessions (fixed 10/20-pt targets)
NQ asia: 1 positive cell of 2,688. NQ london: 123 of 3,080 positive on 2020-22, 37% stay positive (noise is 50%).
ES rth / asia / london: 0 positive cells - but INVALID: 10 pts on ES (~1/5 of NQ's moves) mostly times out at 120 min
and every timeout counted as a loss; the same bias pushes NQ asia below the line. YM / RTY: no data on the PC.
One NQ london survivor to re-check: short, price stretched above VWAP (z bin 3), 09:00-09:25 NY, TP10 L4:
84.9% (2020-22) / 83.4% (2023-26) vs coin 80%, 402 days - one of 3,080 cells, so luck is likely.
Fix (5b): target = 3% / 6% of the prior day's RTH range (fair per market) and edge measured against the same
samples traded with a random side (fair when slow sessions time out).

## Round 5b - edge map, 2023-26 data only (find 2023-24, check 2025-26), targets scaled, edge vs random side
Share of positive 2023-24 cells still positive on 2025-26 (noise = 50%):
NQ rth 46% | ES rth 52% | ES asia 49% | ES london 54% | NQ asia 56% (>4% cells 59%) | NQ london 58% (>2%: 66%, >4%: 74%, >6%: 77%)
NQ london is the first place with more than noise, on both sides (long cells 66%, short 62%) - not just the bull-market
drift. But each cell is small: mean 2025-26 edge +0.7..+1.0 pt of win rate vs random. Next: stack the cells
(london_model.py) and see if the stack gets large enough to matter.

## Round 6 - London model (stacked 2023-24 cells, one trade a day)
2023-24 edge vs random side +4..+12 pts of win rate -> 2025-26: -2.2..+3.0 pts, every one inside +-1 standard error.
Absolute 2025-26 win rates 61-79%, all at or under the coin line. The stack learned 2023-24's noise; the small London
signal does not grow into a usable edge.

## Round 7 (2023-26 only: chosen 2023-24, shown 2025-26)
- ninety.py: every setup reaches ~85-90% only with a stop 8-12x the target -> one loss erases 9-13 wins; every one is
  at or under the coin line and the random side on 2025-26 (avg -1..-11 pts a trade). The 90% is the far stop, not edge.
- friday50.py: no Friday effect. Previous-week 0.5 (W1): Friday = Mon-Thu on every measure. Current-week 0.5 (W0):
  Friday reaches it less (29-39% vs 50-64%) only because by Friday the week's range is wide (the 0.5 is far);
  'through after touch' 65% on 2023-24 London does not hold on 2025-26 NY (39%). Sub-splits have 5-28 cases.
- policy.py (ZERO-edge random entries, the rules only): the 10 best policies of 2023-24 are ALL positive on 2025-26,
  +$6..+$149 per $81. Common shape: 40-pt target, stop 2-3x, 3 trades a day, no stop after a win, 2-6 MNQ -> more
  variance per day inside the $600 DLL. Every account dies within 120 days (blown 100%); the money is the 9-24% that
  get paid first. Mean of all 216 policies on 2025-26: -$6. First result in this hunt that holds out of sample.

## Round 8 - policy2.py (zero-edge entries, rules only, 2025-26 judged with 20 coin-flip seeds)
Top 5 of 192 (all 60-80 pt targets, stop 1-1.5x, 3-6 trades a day, 4-6 MNQ): 2023-24 +$259..+$316 per $81 ->
2025-26 mean +$63..+$91, positive in 50-80% of seeds (10%-90% of seeds: about -$60 .. +$300).
Bankroll, best policy, 20 evals ($1,620): median net -$720, 10%-90% -$1,620 .. +$7,863, P(net < 0) 69%.
-> positive expected value, but a lottery: most runs lose, a few win big. Robust to the assumed payout rules
(buffer 0/600/1,100, min request 250, first cap 500, no DLL, 5 days: +$60..+$71).

## Round 9 - Alligator fade (alligator.py, user idea, 5-min crosses from 09:00 NY)
User's rule (any cross, first of the day, fade, +10 / -100): 87.3% (2023-24) / 87.6% (2025-26) win vs coin 91%;
-1.51 / -2.70 pts a trade; one loss = 10.6 wins. Every pair, 1 or 3 a day, fade or with the move, 5 exits: at or under
the coin line, averages -6..+2 pts, no row positive in both halves by more than noise (best: teeth-jaw 3/day with the
move +20/-60: +0.16 then +2.14). The Alligator cross carries no edge here.

## Round 10 - AVP touch-and-run (avp_touch.py) and the breakout lab (brk_lab.py)
AVP, user's rule (D 59, +15, stop at the touch high = one loss 4.1 wins): win 69.8% (2023-24) / 65.3% (2025-26) vs
coin 80%; -2.35 / -8.70 pts a trade (1,346 trades). Every D (40/59/80) x target (10/15/20): run AND fade under the coin
line, 2025-26 worse (bigger NQ swings vs fixed points). The fade side does a bit better than the run side, still < coin.
Breakout lab (18,598 fresh 2-min breaks, 6 ingredients, 4 exits, 164 combos): of the top 15 on 2023-24, 5 positive on
2025-26; of all positive 2023-24 combos, 32% stay positive (noise = 50%). Only lead worth a note: squeeze + ES co-break
is positive in both halves with every exit (scalp10 +0.64 -> +0.39, t 1.37; vs random -0.50) - small, not significant.

## Round 11 - combo.py: squeeze+ES entries x the prop policy (36 policies)
2023-24 looked great (signal side +$217..+$394 per $81) - 2025-26: signal +$3 on average, the SAME minutes with a
coin-flip side +$37, random fixed-time entries +$35. The squeeze+ES direction adds nothing; its eval pass (41%) is
no better than the coin-flip side (44%). The 2023-24 numbers were fitted noise.
What keeps showing up in every study: with ZERO-edge entries, a big-target policy on Lucid's rules averages about
+$35..+$90 per $81 on 2025-26 - the account structure, not the market.

## Round 12 - ideas2.py (user ideas)
A) Nearest AVP zone at 01:00 Israel (18:00 NY) and 01:00 NY, bounce / break, VWAP-slope and Alligator filters, 6 exits:
   nothing positive in both halves; every 2025-26 row negative (-0.03..-26 pts). Bounce+VWAP at 01:00 NY looked good on
   2023-24 (+3..+5 pts, n 61) and flipped on 2025-26.
B) 09:30 magnet: the nearest of the last 10 sessions' 09:30 candles, trade toward it (target = the level):
   1-min open as the level: no edge. 5-min candle MIDDLE as the level: above the random side in all 5 stop sizes in BOTH
   halves, positive on 2025-26 (+0.26..+3.33 pts) but slightly negative on 2023-24 (-0.36..-1.44). Weak lead, kept.
   e.g. stop 2x: win 65.3% / 64.1%, -0.84 / +3.33 pts (random -1.03 / -1.73); stop 5x: 73.3% / 78.5%, -1.44 / +1.92.

## Round 13 - kill zone levels (killzone.py, NY lunch 12:00-12:45, same weekday x 4 weeks)
Only cell positive in both halves and above its controls: WALL at 12:00, same weekday, +20 / -100 (one loss = 5.2 wins):
win 77.6% (2023-24) / 83.9% (2025-26), +2.60 / +5.17 pts; random side on 2025-26 -2.92; the 4-random-days control with
the same exit +4.46 / -1.32. One cell of 40 - a lead to re-test, not a finding. Everything else ~0 or negative.

## Round 14 - kz_validate.py (the frozen kill-zone wall, +20 / -100)
NQ 2023-26 +3.86 pts, win 80.4%, t 1.69 (n 230) | NQ 2020-22 (never seen) +1.92, win 72.8% (2020 +5.2, 2021 -3.0,
2022 +2.5) | ES 2023-26 -5.49, ES 2020-22 -2.00 (worse than its random side) | neighbours 8 of 9 positive (+2.3..+5.1),
check at 12:15 ~0 | placebo levels (moved 20-60 pts, 30 runs): mean +0.18, none reached the real +3.86.
Verdict: the levels matter on NQ (placebo) and it holds in unseen NQ years and around its parameters, but it does not
carry to ES and is not significant (t < 2). Promising, not proven. Next: Pine indicator (pine/kz_wall.pine) + paper
trading. Sizing note: -100 pts must stay under the $600 DLL -> at most 3 MNQ (2 MNQ = +$80 / -$400).

## Round 15 - kill-zone wall on every kill zone (kz_multi.py)
5 level sources x 4 check times x 2 exits. Only lunch levels at 12:00 hold in both halves (+20/-100: +3.94 / +6.79).
The book of all cells positive on 2023-24 -> 2025-26: 1.2 trades a day, win 79.7%, -2.67 pts a trade, WORSE than
placebo levels (-1.76); with 2 MNQ only 5 of 23 months reach +$250 with 3 green days. Spreading to more kill zones
adds trades but no edge. Longest losing streak of the lunch wall 2020-26: 3 (= -301 pts, -$1,206 with 2 MNQ).

## Round 16 - VWAP x 369 (vwap369.py) and Asia fib + value area (asia_fib.py), user ideas
VWAP x 369: 80 variants, of the 21 positive on 2023-24 only 19% positive on 2025-26; 369 candles beat non-369 candles
in 54% of variants (coin). Nothing.
Asia fib: of the 17 variants positive on 2023-24, 71% stay positive on 2025-26 (noise 50%) - every survivor has the
AVP filter. The value area adds nothing (helps in 8% of matched variants) -> enter at the fib edge.
Best: Asia 18:00, no VA, AVP 5 days, +20/-60: win 70.7% / 82.9%, +2.48 / +6.52 pts (random side -1.27), one loss = 3.1 wins.
Next: af_validate.py (frozen rule on 2020-22, ES, neighbours, placebo AVP zones, without AVP).

## Round 17 - af_validate.py (Asia fib + AVP, frozen: Asia 18:00, 0.665 / 0.335, AVP within 5, +20/-60)
NQ 2023-26 +4.38 pts, win 76.4%, t 2.01 (n 174) | NQ 2020-22 +1.71, win 71.3% (2020 -1.3, 2021 -1.1, 2022 +8.5) |
ES 2023-26 +1.09, ES 2020-22 -0.76 | neighbours 10 of 10 positive (+0.5..+5.5) | placebo AVP zones mean +2.14, >= real
in 10% | without the AVP filter -0.73 (n 921). Longest losing streak 3-4.
Verdict: the strongest lead so far - robust to its parameters, the AVP filter carries it, positive on unseen NQ years
(weakly). Realistic expectation ~71-76% win and +2..+4 pts a trade, not the 83% of 2025-26. About 44 trades a year.

## Round 18 - asia_wick.py (user ideas: wick ladder, reversed, sweep + close + value area)
A wick ladder (fade the Asia-extreme candle's wick): 24% of the 2023-24 positives stay positive - dead.
B reversed (trade WITH the move out of the wick zone): 70% stay positive (noise 50%) - a real signal, but not the prop
shape: best Asia 18:00, zone 0.5-0.9, D 30, stop 40, target 40: win 64.0% / 57.8%, one loss = 1 win, +7.01 / +4.64 pts
(random -1.39), ~45 trades a year.
C sweep + close + value area: 0% of the 2023-24 positives hold - dead.

## Round 19 - manip.py (04:00-05:30 Israel: 04:22->04:45 'manipulation', value area from 04:45)
Against the manipulation and with it, 40 variants: not one positive on 2023-24; every 2025-26 row negative except one
(+0.16). Win rates 44-85% all bought with the stop (e.g. +5/-40: 81% win, one loss = 9 wins, -2.50 pts). Dead.

## Round 20 - poc.py (POC 07:00-10:00 Israel, first touch, two confirming 5-min closes)
As described: 48% of the 2023-24 positives hold (noise) and the best rows equal their random side (+10/-40: win 82.6 /
86.0%, +3.30 / +3.42 pts, random side +3.51) - the direction adds nothing. Dead.
REVERSED (fade the two confirming candles): 77% of the 2023-24 positives hold. Best in the prop shape: two closes back
beyond the POC, stop 25, target 10: win 78.3% / 82.0%, one loss = 2.7 wins, +2.20 / +4.05 pts (random side +1.17);
~25 trades a year. Lead to validate (2020-22, ES, neighbours).

## Round 21 - avp_learn.py (AVP touch -> reject: VAH / POC limit, or break: retest long; london / NY / asia windows)
reject_va: 0% of the 2023-24 positives hold (e.g. NY D75 +12.75 -> -17.62). reject_poc: 0% (london D50 +21.9 -> -4.6).
break_top: 23%. break_fib: none positive on 2023-24. All dead; win rates 13-78%, mostly R:R-shaped, not prop-shaped.

## Round 22 - accounts.py: the four Lucid 25K accounts, zero-edge entries (rules confirmed by Lucid support)
Best way to trade each (chosen on 2023-24 starts, judged on 2025 starts; net = average paid per account bought - price):
  Pro    $81   4 MNQ, +80/-160 pts, 1 a day: 2023-24 +$130 | 2025 +$215, funded 35%, payout 13%, $3.65 back per $1
  Flex   $68   4 MNQ, +80/-160 pts, 1 a day: +$90 | +$145, funded 29%, payout 9%, $3.14 per $1
  Direct $230  4 MNQ, +40/-40 pts, 1 a day (no eval): +$123 | +$195, payout 28%, $1.85 per $1
  Daily  $216  best -$26 | -$121 - the buffer plus the price kill it.
With no market edge, Pro / Flex / Direct pay on average - but lottery-shaped: 72-91% of accounts bought never pay.
2025 has ~80 start days x 3 seeds - noisy. Small size + big target + one trade a day is the common shape.

## Round 23 - hybrid.py: signal side on signal days (kill-zone wall / Asia fib + AVP), coin flip on the rest
Base 4 MNQ +80/-160, 1 trade a day. Net per account bought (2023-24 | 2025):
  Pro  coin +79 | +129 ($2.59 per $1) | hyb_big +22 | +23 | ctrl_big (opposite side) -0 | +22 | hyb_own +32 | +26 | sig_only -22 | -74
  Flex coin +56 | +84  ($2.23 per $1) | hyb_big +8 | -3   | ctrl_big -12 | -11              | hyb_own +20 | +25 | sig_only +16 | -54
  hyb_big beats 45-70% of 20 random-side placebo runs (bar: 95% in both periods) -> the signal side adds nothing.
Every version with signal days is worse than plain coin at 09:31: the signal TIMING (03:00-12:00 entries) hurts the
+80 target more than the side helps. Keep the plain 09:31 coin trade for the prop structure.

## Lucid support answers, 04.12.2026 (Pro 25K)
No rule bans bots / random entries (payouts can be denied for breaking the T&C) | max 5 active funded accounts per
household | no minimum days between payouts | no monthly or activation fee | 90% split | after a payout the MLL locks at
start + $100 | live after the 5th payout. -> lucid.py min_days 3 -> 1 (accounts.py already used 1); audit.py budget test
now caps 5 funded accounts at once.

## Round 24 - audit.py (every account its own coin, block-bootstrap CI, 9 tests) - the honest number
Baseline Pro 4 MNQ +80/-160 09:31, 2023-25 starts: net +$37 per account, 90% CI [+22, +51], $1.45 back per $1
(NOT 2.6-3.65: the earlier runs shared one coin across accounts and picked the best of the grid). 92.7% never pay.
By start year: 2023 +40 | 2024 +5 | 2025 +58 | 2019-22 +21 | 2015-18 -33 | 2011-14 -74 (NQ moved far less then: an
80-pt target is a different trade). Random walk with each day's average volatility: +10 / -0 / +2 -> the rules alone
are ~break-even; the money comes from the high volatility right after the open (09:31 +34, 10:30 +31, 12:00 0,
03:00 -15). Neighbours: a plateau around +80/-120..-160 at 3-4 MNQ. Costs: holds to 1.5 pts + 2 pts stop slip, dies at 3.
Every rule variant stays positive (+18..+42). Budget (5-funded cap): 5 evals a week for 6 months -> median +$3,186,
10% worst -$3,836, P(down) after 6 months 39% / 12 months 28%, cash needed median $2,677 (90%: $5,597).
Verdict: a small, real-looking edge that depends on NQ's opening volatility; it would have lost in 2011-18.
Next: scale target / stop to the recent opening volatility so it does not depend on the regime.
Lucid answers 2: no eval time limit (sim cuts at 60 days -> slightly conservative) | 40% consistency per payout cycle,
resets after each payout (= sim) | copy trading not banned (but independent coins per account are better: same EV, less risk).

## Round 25 - side0931.py: value of a direction edge, and 20 side predictors at 09:31
A. Better side forced on p of days (2023-25 starts): 50% $1.52 | 52% $1.95 | 55% $3.03 | 58% $4.13 | 60% $5.50 | 65% $9.60
   back per $1 -> every point of direction accuracy is worth ~+20% in this structure.
B. 10 rules x follow/fade: right 46-54% everywhere; of the 10 above 50% on 2023-24, 5 stay above on 2025-26 (= noise);
   none passes (best 2025-26 p 0.12). Top 3 by 2023-24 as accounts on 2025: prev_day follow $0.71, prev_vwap follow
   $1.95 (CI -71..+256), overnight fade $0.99 vs coin $1.68. A fixed rule puts every account on the same side, so its
   CI is huge (the 2023-24 "$4.08" is in-sample luck). No 09:31 direction predictor found.
Note: telling 52% from 50% needs ~2,400 trades (~10 years of 09:31 trades) - a 2023-26 window cannot see such an edge.

## Round 26 - volscale.py: target = a x V (median 09:31-10:31 range, last 20 days), stop 2x, stop ~$640
V by year: 2011-17 16-26 pts | 2018-19 ~45 | 2020-21 ~94 | 2022 163 | 2023-24 108-116 | 2025 154 | 2026 216.
a chosen on 2023-24: 0.7 ($1.52). Judged ($ back per $1, fixed 80 vs scaled): 2011-14 0.11 vs 0.58 | 2015-18 0.60 vs
0.97 | 2019-22 1.33 vs 1.21 | 2023-24 1.33 vs 1.38 | 2025 1.51 vs 1.29.
Verdict: scaling the target does NOT rescue the quiet years. The structure pays only when NQ is volatile (V >~ 45 pts,
2019 onward); in quiet years a small target makes the fixed cost per trade too large and the edge is gone.
It is a volatility-regime bet. Today's regime is the most volatile on record (V 216 in 2026). Practical guard: stop
buying evals if V falls below ~50 (a rule set after seeing the data - treat it as a guard, not as tested).

## Round 27 - firms.py: break-even eval price ("worth" = avg $ paid per eval bought), 4 MNQ +80/-160 (2023-24 | 2025)
Lucid Pro 25K $105 | $135 (price $81 -> pays) | Tradeify Builder 25K $88-97 | $88-118 | Tradeify Rapid EOD 25K $69-70 | $75-90.
Other ways (3 MNQ, +100/-200, 5 MNQ +80/-120) give the same picture. Tradeify is worth buying only below ~$85 (Builder)
or ~$65 (Rapid EOD), and only with a written yes on bots + copier (support did not answer it).

## Round 28 - firms.py with Tradeify site prices ($69 for 25K with code DEC), worth per eval (2023-24 | 2025)
4 MNQ +80/-160: Lucid Pro $105 | $135 (price $81) | Tradeify Select Flex, eval consistency 50%: $99 | $123 (price $69)
| Select Flex 30%: $70 | $72 | Select Daily: $32-66 (the $600 cap + $500 DLL kill it) | Rapid EOD $68-84 | Builder $88-103.
-> Tradeify Select 25K FLEX with 50% eval consistency is as good per $ as Lucid Pro (~1.4-1.8x) - IF the Flex funded
rules hold (assumed: no buffer, 50% of profit per payout, min $250, every 5 days) and $69 is the price with 50% chosen.
Neighbouring cells move +-20$, so differences under ~$20 are noise. Daily path and 30% consistency: do not buy.

## Round 29 - rdm_prop.py: RDM as the bot's daily trade in Lucid Pro
Port check (0.5 ATR stop, hold to 15:55): 2012-19 +0.100 R (t 2.8) | 2020-22 +0.068 | 2023-24 +0.084 | 2025-26 +0.137
(high vol +0.13 / +0.13 / +0.08 / +0.17) - matches rdm.py; real but thin, t < 2 in each recent window.
$ back per $1 (2023-24 | 2025 | 2019-22): coin 1.39 | 1.57 | 1.26 ; rdm_shape (RDM side, +80/-160) 2.10 | 2.57 | 0.64 ;
rdm_own 1.33 | 1.59 | 0.86 ; rdm_own_hv 1.14 | 2.31 | 1.19 ; rdm_only 0.95 | 1.39 | 0.24.
Placebo (rdm_own exit, coin side on RDM days): rdm_own beats 100% of 20 runs in both 2023-24 and 2025 -> the RDM SIDE
is real. But no RDM way beats the plain coin in all three periods (rdm_shape loses in 2019-22, the CI is wide because
every account takes the same side). Verdict: RDM does not reliably improve the prop structure.

## Round 30 - scalp_lab.py: 5 scalp families, 51 variants (edge = signal side vs both sides at the same entry)
0 variants with edge t >= 1.5 on 2023-24; 23 with edge > 0 on 2023-24, 13 keep it on 2025-26 (57%; noise 50%).
F1 drive pullback D1.5 P0.3 is strong on 2025-26 (t 2.3-3.0) but negative on 2023-24 and 2019-22 -> regime luck.
F3 ignition M3 is positive on 2019-22 (+0.05..+0.13) but ~0 on 2023-26. Verdict: no scalp edge.

## Round 31 - avp10.py: AVP ladder zone touch x 10:00 NY reversal (768 variants, user idea)
None passes. Persistence: 145 variants with avg R > 0 on 2023-24, only 31 stay > 0 on 2025-26 (21% - worse than noise:
the 2023-24 winners turned into 2025-26 losers). Best 2023-24 (L1, 09:45-10:05, limit at far/mid edge, 20-pt stop):
+0.15..+0.29 R -> 2025-26 -0.19..-0.44 R.
Two real signals, neither tradeable as built: (1) the real AVP zones beat zones moved 0.3-0.7 S in 90-100% of 20 runs
(the levels are special vs random levels) but their own avg R over 2023-26 is still -0.01..-0.08; (2) the fade beats the
other side at the same entry in almost every limit variant (edge +0.2..+0.5 R in all three periods), yet both sides lose
with these stops - price tends to pierce the zone first. Next: wider stops (beyond the next zone / 0.5-1 S), entry after
the pierce.

## Round 32 - avp_event.py: do AVP zones show reversals? (13,184 first touches 2011-26 vs zones moved 0.3-0.7 S)
Difference = % reversal-first (X both ways, X = 0.1/0.2/0.4 S) at real zones minus moved zones:
  all zones, touch   2011-18 ~0 | 2019-22 ~-0.5% | 2023-24 +1.1..+2.8% | 2025-26 +0.1..+2.3%
  all zones, pierce  2011-18 ~0 | 2019-22 -1.3..-2.2% | 2023-24 +2.1..+2.6% | 2025-26 +2.3..+3.7%   (n ~800-1300 a period)
  09:45-10:05 touch  negative in every period (-2..-10%): at 10:00 the first touch tends to CONTINUE through the zone
  09:45-10:05 pierce 2011-18 -1..+3% | 2019-22 -1..+1% | 2023-24 +2.6..+5.7% | 2025-26 +2..+10%
  L1, 09:45-10:05 pierce  +3.4/+4.9/+4.2 | -0.4/-1.1/+7.4 | +16.9/+14.0/+13.7 | +4.5/+1.2/+11.2  (n 38-273, small)
Verdict: the user's read is partly right. AVP zones show a reversal tendency in 2023-26 (+2-4% vs moved zones, after
the zone is PIERCED, not at the first touch), strongest around 10:00 NY; nothing in 2011-22. The 10:00 pattern is
"pierce first, then reverse". A symmetric +-X trade from the far edge at p ~53-58% is worth ~0.06-0.16 X per trade
before costs. Next: forward (paper) test of 'L1/all zones pierced 09:45-10:05 -> fade from the far edge, +-0.4 S'.

## Round 33 - avp_pierce.py: AVP pierce & reverse at 10:00 as a real trade (18 fixed variants, every trade counted, 0.5 pt cost)
CHOSEN on 2011-24: L1 only, stop 0.4 S, target 1.5 x stop (2011-24: 461 trades, +0.04 R).
JUDGED on 2025-26: 66 trades, win 48%, +0.19 R (t 1.2), +5.8 pts a trade, +12.3 R; moved zones -0.14 R (real beats 20/20).
By period: 2011-18 -0.07 R | 2019-22 +0.03 | 2023-24 +0.45 (t 3.1) | 2025-26 +0.19.
Neighbours on 2025-26: L1 0.4 S x1.0 +0.16, x2.0 +0.06; 0.6 S +0.01..+0.10; all zones 0.4-0.6 S +0.06..+0.18; 0.2 S
stops lose everywhere (too tight). Stop now ~22 pts (S ~55), target ~33 pts, ~33 trades a year.
Verdict: the first idea to pass every pre-set gate honestly (chosen on old data, positive on unseen 2025-26, beats moved
zones, neighbours positive). Evidence is still thin (t 1.2 on 66 trades) and the effect is recent (2023+). -> paper trade.

## Round 34 - avp_pierce2.py: stop inside the next AVP zone (user idea from 27 Jul 2026), 39 fixed variants, 2023-26 only
Chosen on 2023-24: stop 2 pts inside the next zone's near edge, cap 1 S (else 0.4 S), target 2x -> 2023-24 +0.51 R ->
2025-26 +0.09 R (36% win), WORSE than the current rule (0.4 S, 1.5x: +0.19 R). Same stop with 1.5x: +0.43 / +0.21 R
(= current rule in R, but the stop is ~34 pts instead of ~22, so +9.8 vs +5.8 pts a trade at the same contract count).
Skipping trades whose next zone is far makes everything worse. Verdict: the structural stop does not improve the edge per
unit of risk; keep stop 0.4 S, target 1.5x.

## Round 35 - avp_pierce3.py: candle-close invalidation (user idea, 29 Jul 2026) and targets, 2023-26 only
Base (limit at far edge, 0.4 S, 1.5x): 2023-24 +0.45 R | 2025-26 +0.19 R.
A wait for the pierce minute's close (skip if it closes beyond): best on 2023-24 +0.15..+0.27 -> 2025-26 -0.25..+0.02.
B limit + exit at that close if beyond: chosen B 0.10 S +0.40 -> 2025-26 +0.06 (worse than base).
C trade the break at that close: negative in both periods (-0.08..-0.20 | -0.34..-0.50) - a close beyond the zone is
NOT a break; those trades still reverse often enough. mu target +0.42 | +0.13; half-off +0.43 | +0.12 (both below base).
Verdict: nothing beats the base rule. Keep: limit at the far edge, stop 0.4 S, target 1.5x, no close filter.

## Round 36 - avp_engine.py: breadth, execution, filters, QT FVG (NQ + ES, 2019-26; choose 2023-24, judge 2025-26)
Breadth (avg R 2023-24 | 2025-26): NQ all zones 10:00 +0.33 (168) | +0.18 (150); NQ all zones 11-13 +0.17 | +0.19;
NQ L1 10:00 +0.45 | +0.19; 10-11 windows fail 2025-26; 13-15:30 ~0. ES: negative everywhere -> NQ-only. 2019-22 ~0 / negative.
Execution: deep entry, break-even, 10/20-min exits - none better in both periods.
Filters: best 2023-24 gains are inside the permutation null (95th pct) on both boards -> could be luck; none adopted.
QT FVG: helped 2023-24 (NQ all, gap present +0.30 vs +0.15) but reversed 2025-26 (-0.01 vs +0.07; QT rule -0.07) -> no.
Candidate book v1: NQ, all AVP zones, windows 10:00 and 11-13 (~110 trades a year, ~+30 R a year in 2023-26) - the two
windows were picked after seeing 2025-26, so the clean number is still NQ L1 10:00 (+46 R over 2023-26).

## Round 37 - avp_engine2.py: self-checks pass; what the trade looks like (NQ, 2023-26)
A1 reproduce OK (140/140) | A2 look-ahead OK (2 leaky features fixed first) | A3 random walk: -0.08 R (clean), -0.07 R (v1)
vs real +0.33 / +0.23 | A4 moved zones: real beats 20/20 for both books | A5 same rule at 13:45 / 14:45: ~0 (10:00 is special).
Books 2023-26: clean NQ L1 10:00 140 trades +0.33 R (t 3.1) +45.6 R, max DD -5.7 R, streak 4, 63% months up;
v1 NQ all zones 10:00 + 11-13: 540 trades +0.23 R (t 4.2) +122 R, max DD -9.6 R, streak 6, 77% months up, ~138 trades/yr.
Costs 1.5 pts: still +0.26 / +0.16 R. MFE: 61% reach 1 R, 54% reach 1.5 R, only 14% reach 2 R -> 1.5x target is right.
Outcomes are FAST: median 3 min to a win, 2 min to a loss -> 1-minute ordering matters (fill minute is stop-only);
a second-level check on the days we have is the last execution test. Monte Carlo (iid) v1: P(losing year) 2%, at 1% risk
median +34% a year, worst-5% drawdown -15%. Caveats: v1's windows were picked after seeing 2025-26; nothing before 2023.

## Round 38 - avp_proof.py: pass/fail fixed before the run (book v1, NQ) -> NOT PROVEN
P0 reproduce OK (540/540, +0.226 R). P2 execution PASS: 1 tick through the limit + 1 tick stop slip + 0.5 pt = +0.207 R
(t 3.8); even 4 ticks through + 2 slip + 1 pt = +0.12 R. P1 FAIL: 2011-22 net -0.127 R (1584 trades, t -4.1), gross
+0.037 R (t 1.2) -> cost does not explain it; days with 2023-26-like relative S: -0.10 R -> volatility regime does not
explain it. 2018-19 were the only positive years before 2023. P3 FAIL: ladder width (lambda) x0.8 -> +0.003 R, x1.2 ->
+0.03 R; every other parameter (stop, target, half-height, window, pierce, hold) +-20% holds >= +0.135 R.
Reading: the edge lives only at the exact calibrated ladder and only since 2023 - consistent with 'watched levels' (A4
moved zones also kill it) but just as consistent with luck. Verdict: no real money; paper trade only.

## Round 39 - noise_band.py: Zarattini noise area (paper) + video 5-min version, NQ 2011-26
A paper version (30-min checks, VWAP/band trailing stop, flat 15:55, 1x notional, 0.5 pt): 2011-22 +0.028 %/day (t 3.1),
2023-24 +0.043 % (t 2.5), 2025-26 +0.040 % (t 1.4); +9.4 pts/trade 2025-26; 13 of 16 years up; Sharpe ~1.
B video (MA + 8-bar breakout + ER > 0.4 + band, stop 2 ACR, trail 3.5 ACR): all 16 variants positive in every period
(2011-22 t ~4-5). Chosen on 2023-24 SMA 50 / ER 10 / ACR 14: 2025-26 +0.108 R (t 1.4), beats 90% of random-side runs ->
FAIL by the pre-set gate (t >= 2, >= 95%). Band alone (no MA/breakout/ER) +0.101 R 2025-26: the video's filters add ~0.
Reading: the gate failed on power (2 years), but this is the first edge in the project positive across 16 years.

## Round 40 - noise_engine.py: noise band (paper rule) on NQ - robustness PASS, sizing, Monte Carlo, with AVP
N1 (pre-set) PASS: every variant (lookback 11/17, checks 15/60 min, cost 1/2 pts, first check 09:45/10:15) keeps 2023-26
> 0 and >= half of base (+0.0416 %/day, t 2.6); weakest first 09:45 +0.0246 % (t 1.2). Random side +0.0211 %/day (NQ drift
+ time in market), 95th pct +0.0346 % -> base beats exactly 95%: the DIRECTION is worth ~+0.02 %/day, half of the total.
2025-26 alone is t 1.1-1.7 in every variant (weaker than 2023-24). Cost 2 pts kills 2011-22 (stops were cheaper in pts then).
N2 sizing 1% target, cap 2 (pre-chosen): 2011-22 +6.2 %/yr Sharpe 0.84 maxDD -11%; 2023-26 +9.9 % Sharpe 1.38 maxDD -7.4%;
12 of 16 years up, worst -3.4% (2016); 2018 +25% is the outlier. Median leverage 0.92 = ~1.2 MNQ per $50k.
2% target, cap 2: 2023-26 +18 %/yr, maxDD -9.8%. N3 block Monte Carlo (1%/2): median year +9.7%, bad 5% year -1.1%,
losing years 7%, bad 5% maxDD -7.9%. N4 daily correlation with AVP v1 -0.03; both together 2023-26 +27.7 %/yr Sharpe 2.47
maxDD -5.8% - but AVP is NOT proven (round 38), so only the noise band leg counts as evidence.
Verdict: the noise band is the project's first robust edge (16 years, survives every pre-set test, thin in 2025-26).
Next: Pine indicator for paper trading, both legs side by side.

## Round 41 - noise_improve.py: 7 pre-set families + late-day leg (choose 2023-24, judge 2025-26, random-walk cost control)
Base Sharpe at 1x: 2011-22 +0.90 | 2023-24 +1.72 | 2025-26 +1.03. Adopted by the rules: confirm (entry needs price beyond
the band AND VWAP - which is the paper's own entry; our base had simplified it) 2011-22 +1.02, 2025-26 +1.04, real gain
+0.10 vs noise 95th +0.03; trail=band (stop on the band only) +0.03 vs +0.02 - cosmetic. Combined 2011-22 +1.00 |
2023-24 +1.81 | 2025-26 +1.04: the judge years do not move; the gain is consistency over 2011-22.
Rejected: wider band (1.25/1.5), long only, 1-2 entries a day, earlier last entry, either vol filter (each worse on
2025-26 or over 2011-26), late 15:30 leg (negative in every period, Gao et al. does not hold on NQ futures here).
Verdict: the rule is already near its best; switch to the paper's entry (band AND VWAP). Further gains must come from
other markets (portfolio), not from more rules.

## Round 42 - portfolio.py: The Algo v2 = noise band NQ + RDM NQ (risk parity, 10% vol target, rules fixed in advance)
Legs alone (Sharpe 2011-22 | 2023-24 | 2025-26): NB-NQ +1.00 | +1.97 | +0.66; RDM-NQ +0.71 | +0.77 | +1.70;
NB-ES +0.14 | +1.11 | +0.14; RDM-ES +0.41 | +0.28 | +1.10; AVP-NQ -1.04 | +2.56 | +1.68. No RTY / YM data.
Correlations: NB-NQ/RDM-NQ 0.41, NB-NQ/NB-ES 0.70, RDM-NQ/RDM-ES 0.63, AVP ~0 with everything.
Forward selection: RDM-NQ JOINS (2011-24 1.14 -> 1.16, 2025-26 0.66 -> 1.39). NB-ES, RDM-ES, AVP-NQ rejected (all hurt
2011-24; AVP lifts 2023-26 to 2.2-2.8 but its 2011-22 is -1.04).
Chosen NB-NQ + RDM-NQ: 15 of 16 years up (worst 2019 -2.1%); 2011-22 +11.8 %/yr Sharpe 1.05 maxDD -12.3%; 2023-26 +21.8 %/yr
Sharpe 1.55 maxDD -14.5%. Block Monte Carlo from 2023-26 days: median +21.6%, bad 5% year -1.7% - optimistic: the long-run
(2011-22) rate at the same vol is ~+12 %/yr. Note: vol-scaled NB-NQ is weaker in 2025-26 (0.66) than at 1x (1.04).

## Round 43 - algo_checks.py: The Algo v2 (NB-NQ + RDM-NQ) passes every pre-set backtest check
Base Sharpe 2011-26 1.19 (2011-22 1.05 | 2023-24 1.78 | 2025-26 1.39). C1 walk-forward (settings re-chosen each year from
the past only): 1.29 - the fixed rule is not an overfit. C2 costs x2: 0.88 (x3: 0.58; old years hurt most - cheaper NQ in
points then). C3 every entry/exit 1 minute late: 0.99. C4 bootstrap 5th pct 0.83; without 2018: 1.10. ALL PASS ->
paper trade The Algo v2. lab/algo2.json (R units, 1R = 0.63% of the account a day) feeds the Lovable page.

## Round 44 - algo3.py: noise band vs the live Algo (RDM + Gotobi), 2012-26, 10% vol books
Correlations: NB/RDM 0.42, Gotobi ~0 with both. Sharpe 2012-22 | 2023-24 | 2025-26 | 2012-24 | 2012-26:
OLD RDM+Gotobi 1.61 | 0.83 | 2.09 | 1.49 | 1.58;  V2 NB+RDM 1.09 | 1.78 | 1.41 | 1.20 | 1.23;
V3 NB+RDM+Gotobi 1.80 | 1.67 | 1.90 | 1.78 | 1.80.
Pre-set gate (beat OLD on 2012-24 AND 2025-26): 2012-24 yes (1.78 vs 1.49), 2025-26 no (1.90 vs 2.09) -> NB does NOT join.
The gate is kept as written (not changed after seeing results). OLD passes all checks: walk-forward 1.54, costs x2 1.42,
1 min late 1.57, bootstrap 5th pct 1.14, without 2016 1.48. lab/algo3.json = OLD book for the page.
V3 stays a paper candidate: re-judged on new data only (pre-set: after 6 months of paper, V3 joins if its live Sharpe
beats OLD's over the same days).

## Round 45 - candle30.py: "candle moves 30 pts from its open -> go with it, target 10" - DEAD
Rule from the user; stops (10/20/30/none), candle 1/3/5/15 min, RTH/ETH fixed before the run.
- 2023-24: all 32 variants negative (t -0.6 to -11). Best = ETH 3m no stop, -0.56 pts/trade, t -0.64.
- Judged once on 2025-26: n 6478, win 94.8 %, **-3.67 pts/trade, t -3.57** (cost 1.0: -4.17). 2020-22 info: -2.02, t -2.60.
- Random-side twins (coin-flip direction, same exits): median -3.10, 95th pct -2.05 -> the rule is WORSE than a coin flip.
- Win rates sit below the random-walk break-even for every stop (stop 10: 45 % vs 50 %) -> after a 30-pt move NQ tends to
  come back. A FADE version (same trigger, opposite side) is a new idea: it needs its own pre-registered test, not a pick
  from this table.

## Round 46 - candle30b.py: the 30-pt candle rule with 13 stops (5..100, none) x 4 candles x RTH/ETH, both sides - DEAD
- WITH (the rule): all 104 variants negative on 2023-24. Chosen RTH 15m stop 5 (-0.51) -> 2025-26 **-0.82 pts, t -10.67**,
  below the random-side twins (median -0.58). 2020-22: -0.68.
- FADE (opposite side, limit fill needs a trade-through): all 104 negative on 2023-24. Chosen ETH 15m stop 5 (-0.15) ->
  2025-26 **-0.35 pts, t -6.33**; it does beat the twins (95th pct -0.40), i.e. there is a little reversion after a 30-pt
  move, but far less than the 0.5-pt cost. 2020-22: -0.26.
- The least bad cells are always stop 5: small trades lose least because the cost is the whole story (and 1-min bars flatter
  tiny stops a little). Stop size does not create an edge here. Both sides closed.

## Round 47 - body30.py: 1-min candle BODY >= 30 pts -> trade its direction at its close (384 target/stop/hold variants) - DEAD
- 2023-24: 144 of 384 variants positive; best RTH target 20 / stop 30: +2.23 pts, t +2.64 (n 790).
- Judged once on 2025-26: V1 prop (RTH t8/s60) **-1.74, t -5.50**; V2 = V3 (RTH t20/s30) **-1.69, t -5.00**, win 57.5 %.
  Both below the random-side twins. 2020-22 info: +0.63 / -0.22.
- Why: a fixed 30-pt body is rare at NQ 13-17k (915 signals in 2023-24) and routine at NQ 21-27k (5,345 in 2025-26):
  the same number means a different candle. The 2023-24 edge was the rare big candle; it did not survive the price level.
  A size-relative trigger (body vs recent range / ATR) is a new idea and would need its own pre-registered test.

## Round 48 - trail30.py: body30 signal, stop 30 stepping 5 per 5 in favour, no target (RTH / ETH / 15-17 Israel) - DEAD
No parameters chosen, every period out-of-sample. Win ~35 %, avg win ~+35 pts, avg loss ~-19, losing streaks 11-16.
RTH 2020-22 +0.11 | 2023-24 +1.79 (t 1.4) | 2025-26 -0.81 (t -1.6). ETH -0.14 | +0.45 | -0.44.
15-17 Israel: -0.37 | -0.16 | **+0.62 (t 0.7)**, below the twins' 95th pct (+1.13). Not one window is positive in all
three periods -> no edge; the trailing exit only reshapes the noise.

## Round 49 - il30.py: 30-pt 1-min candle (BODY / TOUCH), signals 15:00-17:00 Israel, 112 stop/target/trail variants each - DEAD
- BODY: 62 of 112 positive on 2023-24, only 13 % stay positive on 2025-26 (noise 50 %). Chosen stop 30 / target 15:
  +2.18 (t 2.05) -> 2025-26 **-1.23, t -2.49**. Dead.
- TOUCH: chosen stop 10, no target, 5-pt step trail: +1.91 | +2.51 | **+3.03 (t 6.8)** in 2020-22 | 2023-24 | 2025-26 -
  but random-side twins make the same (+2.77 median, 95th +3.40) -> the side adds nothing.
- ENGINE CHECK (scratchpad rw_il30.py): a 1-second random walk built into 1-min bars (range ~27 pts, like the NQ open)
  gives TOUCH stop 10 + trail **+2.85 pts, t 14**, and TOUCH stop 10 no target +6.37 - with NO edge in the data.
  => with 1-min bars, stops smaller than the 1-min range are not testable: the bars cannot say what happened inside the
  minute and the engine's choices (entry minute: close only; trail moves after the check) flatter tight stops by ~+3 pts.
  The real TOUCH +3.03 equals that artefact. Wide stops (>= 30) are not affected (random walk: -0.8 to -1.2 = cost).
  Rule from now on: any stop below ~the median 1-min range needs second or tick data, or it is not judged.

## Round 50 - kz_lab.py: kill-zone wall x every tool (VWAP, hours, distance, level type, SMT/PSP with ES, FVG, QT FVG,
## iFVG entries, value area, POC, fib, AVP, round numbers, exit + ATR grids) - nothing adds a proven edge
Base (fade the touch +20/-100), 392 touches: 2023-24 +2.60 (77.6 %) | 2025-26 +5.62 (84.4 %) | 2020-22 +1.92 (72.8 %),
each t < 2 (pooled ~+3.1 pts).
A. Filters: 0 of 12 beat 200 random subsets on 2025-26; 5 of 12 chosen on 2023-24 also beat the base on 2025-26 (noise).
   Consistent in all three periods but not significant (n 31-50 per period): RTH-VWAP NOT behind the level +7.66 / +6.48 /
   +7.00; touch in the 12:00 hour +3.49 / +6.19 / +3.25; level not near yesterday's VAH/VAL/POC +3.96 / +5.17 / +3.32.
   SMT vs ES and round numbers: no value beats the base on 2023-24.
B. Entries: chosen iFVG-30 (+6.42 on 23-24) -> +2.39 on 25-26, -9.73 on 2020-22. PSP vs ES, close-back: no. Limit at the
   touch stays best.
C. Exits: the +40 targets win on 2023-24 (+8.19) and 2025-26 but lose on 2020-22 (-0.5..-2.7). +20/-100 stays.
D. Combo (iFVG-30, +40/-80): 2025-26 +3.91, 2020-22 -6.83 -> worse than the base.
Next if wanted: one pre-registered check of 'RTH VWAP not behind the level' + 'touch before 13:00' on 2020-26 pooled,
with neighbours and placebo - the only signals that repeat in all three periods.

## Round 51 - propbook.py: Kill-zone wall + Asia fib on Lucid Pro / Flex (eval window 250 days; size chosen on 2023-24 starts)
Trades 2020-26: KZ 392 (77.3 %, +3.06 pts) | AF 338 (74.0 %, +3.08) | together 730, ~105 a year.
Net per account bought (judge 2025 starts | 2020-22 starts):
  Pro  KZ 5 MNQ +157 | -64    AF 8 MNQ +53 | +168    KZ+AF 8 MNQ +62 | -3
  Flex KZ 5 MNQ +233 | -28    AF 8 MNQ +54 | +58     KZ+AF 8 MNQ +113 | +25
Payout rates only 3-27 %: lottery-shaped. Net jumps between neighbouring sizes (Pro KZ 4 MNQ +28, 5 MNQ +142) -> noisy;
accounts started on nearby days share trades, so the real sample is small. The chosen sizes put one stop at ~$1,000 =
the max loss: a fresh account dies on its first loss.
Positive in both judges: Flex AF, Flex KZ+AF, Pro AF. Not yet compared with the zero-edge coin under the SAME 250-day
eval (audit.py's +$37 used 60 days) -> that comparison decides whether the leads add anything to the account rules.

## Round 52 - eliav_ctx.py: Eliav's decoded entry (fresh 2-min 30-min breaks, his windows) x 14 context filters - DEAD
32,970 breaks 2020-26. Base +15/-55/10 min: -0.43 | -0.79 | -0.85 pts (23-24 | 25-26 | 20-22), win 54-63 %;
+10 and +20 shapes the same. Random side -0.54: the break direction adds nothing.
Filters: 1 of 13 beats the random subsets on 2025-26 (second break, still -0.63 = noise level for 13 tries); 5 of 13 keep
their 2023-24 gain (noise). Our proven legs as a compass do not rescue it: RDM agrees -0.24 | -1.00 | -0.56,
noise band on +0.13 | -0.81 | -0.63.
Combo (nb, no gap, expansion, day/week, opening drive, 2nd break, NY): +2.29 on 2023-24 -> -2.62 on 2025-26, -2.41 on
2020-22 = fitted noise.
Reading: his ENTRY carries no edge in any context we can measure. Whatever makes his P&L is in the management
(adds against the position, exits) or in what he chooses to show - test the scale-in model next, not more entry filters.

## Round 53 - avp1100.py: reversal limit at the nearest AVP zone, 11:00-11:30, run to target (user idea)
- 11:00 Israel (04:00 NY), 5-session zones: 0 of 45 positive on 2023-24 - dead. Same-weekday Asia zones: too few trades.
- 11:00 NY, 5-session zones: 14 of 45 positive on 2023-24, 10 of 14 stay positive on 2025-26 (71 %, noise 50 %).
  Chosen near edge, stop zone + 5 (median 40 pts), target 40: +2.95 (54 %) | 2025-26 **+3.47 (65 %, t 0.62)** |
  2020-22 **-3.55**. Moved zones: real beats 97 % of 30 placebo runs (2023-26) -> the zones matter since 2023, like
  AVP Pierce, and again not before. ~53 trades a year. Gate FAIL (t, twins). Weak lead, same shape as the other AVP finds.

## Round 54 - megabook.py: every live leg in one risk-parity book (10 % vol) - no book replaces The Algo by the gate
Legs alone (Sharpe 2012-22 | 23-24 | 25-26): RDM +0.63 | +0.94 | +1.34 · Gotobi +1.82 | +0.83 | +1.70 · NB +1.08 | +1.81 |
+1.04 · KZ +0.08 | +0.67 | +1.43 · AF -0.29 | +0.69 | +1.40 · AV11 -0.66 | +0.26 | +0.31 · Pierce -1.01 | +2.45 | +1.59.
Satellites: all four positive in BOTH 2023-24 and 2025-26, all flat-to-negative 2012-22 (correlations to the core ~0).
Books: OLD (RDM+Gotobi) +1.61 | +0.83 | +2.09, 18.7 %/yr, DD -16.6 % · CORE (+NB) +1.80 | +1.67 | +1.90, 21.6 %/yr,
DD -10.6 % · SAT +0.22 | +2.22 | +3.21 · MEGA +0.56 | +2.59 | +3.02, 13 %/yr, DD -20.3 %.
Gate: CORE misses only 2025-26 (-0.20, as in round 44); SAT / MEGA lose 2012-22 by >1 Sharpe.
Reading: since 2023 the AVP-type legs add a lot (MEGA 2023-26 Sharpe ~2.8) - but nothing before 2023 says it lasts.
Choosing MEGA now would be a bet on the post-2023 regime, not a passed test.

## Round 55 - anomaly_lab.py: documented effects, fixed rules, NQ 2011-26 in four blocks
- OVERNIGHT hold (buy 15:59 close, sell 09:30 open): +0.70 | +2.42 | +12.53 | +14.41 pts (2011-16 | 17-22 | 23-24 | 25-26),
  win 54-57 %, t +2.96 -> KEEP. After a red day (OVNR) t +2.36, above the 20-day average (OVNT) t +2.84 -> KEEP.
  Long-only: a paid risk premium for holding NQ overnight (gap risk), not a free edge. Prop accounts usually must be
  flat before 16:59 NY -> the prop version needs the 18:00 open -> 09:30 hold (to test).
- GAP fade: positive in all four blocks (+0.50 | +1.10 | +4.20 | +13.58) but t +1.55 -> no (lead).
- Turn of month: 2011-16 negative -> no. NQ/ES pair: t -3.56 -> dead.
## Round 56 - fib1042.py: user's 10:42 -> 10:49 Israel fib leg, limit at the retrace until 11:30 - DEAD
0 of 120 variants positive on 2023-24. Chosen (0.5, stop at the leg start, ext 0.618, out 11:30): -0.37 | 2025-26 -1.55
(t -2.12) | 2020-22 +0.35. Placebo anchor times: the real pair beats only 30 % of random pairs.
## Round 57 - fib369.py: is '369' the secret of that rule? - NO
Every NY anchor 03:00-04:20: 369 minutes -0.98 vs others -0.94 (2023-26), -0.78 vs -0.79 (2020-22) = the same.
3:42 ranks 76 of 81 on 2023-26 (4 of 81 on 2020-22): no stable special minute. Third test of 369, third null.

## Round 58 - night_lab.py: where the overnight premium lives + the prop-legal version
Long holds, pts per NQ after 0.5 (2011-16 | 17-22 | 23-24 | 25-26):
  N1 18:00->09:30 (prop-legal) +0.60 | +2.78 | +9.58 | +13.78, t +3.23 KEEP · N2 18:00->03:00 (Asia) +0.27 | +3.94 |
  +5.65 | +11.58, t +3.76 KEEP, max DD only -1,774 pts@20k (N1 -5,849) · N3 03:00->09:30 t -0.08 no ·
  N5 = N1 after a red RTH day t +2.82 KEEP (+31.41 in 2025-26) · DAY 09:30->15:59 t +0.89 no.
  -> the NQ drift sits in the Asia session; London -> NY open and the RTH day add ~nothing.
Gap fade grid: 1 of 12 passes (0.5 ATR, out 12:00, full gap, t +2.27) - about what luck gives with 12 tries -> lead only.
Lucid Pro (net per account, start 2020-22 | 2023-24 | 2025): N1 2 MNQ +66 | +13 | +144 (coin -68 | -45 | -81);
N5 2 MNQ -40 | +240 | +717. Payouts in 5-27 % of accounts. Worst night -1,039 pts (a gap that kills any account).

## Round 59 - asia_lab.py: the Asia hold as a book leg + prop sim
Hour map (bp, long, 4 blocks): all-four-up hours 19:00, 20:00, 23:00, 01:00, 11:00, 16:00; 10:00 NY is negative in all four.
Asia holds (pts/NQ 2011-16 | 17-22 | 23-24 | 25-26): 18->03 t +3.76 KEEP (+0.27 | +3.94 | +5.65 | +11.58);
18->03 after red day t +3.26 KEEP (+22.62 in 25-26); 18->03 disaster stop 1.5x Asia range t +3.72 KEEP, worst night -642
(was -1039); 20->03 t +2.68 KEEP (weak recent); 18->00 / 18->02 / trend filter: no. 2011-16 is barely positive everywhere.
BOOK: ASIA corr ~0 with RDM / Gotobi / NB. CORE + ASIA Sharpe 1.94 | 2.13 | 2.23 (2012-22 | 23-24 | 25-26), 2.01 overall,
+24.1 %/yr, DD -9.1 % vs CORE 1.80 overall, DD -10.6 % -> ASIA beats in all three periods -> JOINS the book (pre-registered gate).
Lucid Pro (net/account 2020-22 | 23-24 | 25): stop 1.5x 1 MNQ +69 | +961 | +323 (coin -81 | -81 | -21), payouts 10-44 %.
Coin cells swing up to +626 on single seeds -> next round uses 20 coin twins (95th pct) before calling the prop version real.

## Round 60 - asia2.py: robustness of the Asia hold (18:00 -> 03:00, stop 1.5x)
Placebo windows (9 h long, t by start hour): 19:00 3.79, 18:00 3.76, 23:00 2.98 ... 01:00 2.37; every start 02:00-07:00
t 0.76-1.11 -> the drift is an EVENING/Asia effect (18:00-01:00 starts), not 'any 9 hours of long NQ'. 18:00 ranks 2/14.
Stop plateau: 1.0 / 1.25 / 1.5 / 2.0 / 2.5 / 3.0 x all KEEP (t 3.44-3.80) -> no lucky point. Worst night -432 at 1.0x.
ES (second market): t +0.80 plain, +0.56 stopped -> FAILS. The effect is NQ-specific (tech), not 'the market rises in Asia'.
Weekday: no day carries it alone; Wed best (t 2.52), Tue 2025-26 -31.7 pts (32 % wins), Fri weakest (t 0.49).
Lucid vs 20 coin twins (95th): Pro 1 MNQ +69 | +961 | +323 vs 95th +163 | +111 | -22 -> PASS 2/3; Pro 2 MNQ PASS 2/3;
Flex 1 MNQ +79 | +810 | +317 PASS 2/3; Flex 2 MNQ 0/3. -> 1 MNQ is the size.
Verdict: survives 3 of 4 checks; ES failure means treat it as an NQ-tech premium, small size. Next: execution costs (asia3).

## Round 61 - asia3.py: can the Asia hold be traded? -> execution gate FAILS
Year by year (stop 1.5x, cost 0.5): 3 losing years (2011, 2012, 2022) of 16; only 2020 and 2024 reach t >= 2 alone.
2020 + 2024 + 2026 = 9,372 of ~14,600 pts total (~64 %) -> the profit is concentrated in strong NQ years (beta-like).
Execution (t by entry x round-trip cost): 18:05 entry 0.5 -> +3.98 | 1.0 -> +2.80 | 2.0 -> +0.42 | 3.0 -> -1.95.
Entry minute barely matters (18:00 3.72 .. 18:15 4.03). Break-even for t 2 ~ 1.3 pts per NQ round trip.
Pre-registered gate (18:05 + cost 2.0, t >= 2): FAIL (t +0.42).
NQ long / ES short: t +0.93 -> not a significant NQ-vs-ES effect either (ES alone t 0.80 in round 60).
Lucid 1 MNQ at cost 2.0: Pro -64 | +624 | +203 (coin 95th +10 | +122 | -57) 2/3; Flex -43 | +286 | +75 2/3 - both
carried by 2023-24 and 2025 (the strong years above).
Verdict: real but thin; tradeable only if all-in cost per NQ round trip stays near 1 pt -> asia4 tests a limit entry.

## Round 62 - asia4.py: limit entry for the Asia hold (18:05 open - offset, cost 1.0 pt)
MAIN (named before the run: offset 2, valid 19:30): fills 68 %, t +2.43, all four blocks up (+0.48 | +3.14 | +4.24 | +1.72)
-> PASS as a statistical rule. Neighbours: offset 4 / 19:30 t +2.65 KEEP; offset 0-1 t 1.8-2.2 (no).
Adverse selection: the nights the limit misses average +6 to +18 pts (they are the up-and-away nights).
Lucid 1 MNQ MAIN vs 20 coin twins: Pro -45 | -72 | +71, Flex +11 | -5 | -16 -> 0/3 beat the coin's 95th -> FAIL for prop.
Verdict: the Asia hold stays a BOOK leg (CORE + ASIA, round 59); for a single prop account it does not beat chance
once the cost is real. Asia line closed for prop. Next: hour_lab (10:00 short / 11:00 long, ES as judge).

## Round 63 - hour_lab.py: the hour-map hours (data-mined) judged on ES -> DEAD
NQ (cost 1.0): H10 short t -1.20 | H11 long t -0.59 | H16 long t -1.98 | REV (both, 2 a day) t -1.31.
ES (cost 0.25): H10 -1.14 | H11 +0.01 | H16 -1.67 | REV -0.87 -> 0 of 4 pass. The 1-2 bp hourly drifts die at 1 pt cost.
Year by year: H10 short lost every year 2011-19 and won every year 2020-26 (+0.8..+4.6) -> a regime, not a rule; watch only.
Lucid REV vs 20 coins: 1/3 at every size (all of it 2023-24) -> no.
Lesson: seasonality edges of < ~2 pts per NQ trade are not prop-tradeable; we need bigger per-trade expectancy.
Next: nb_prop.py - the noise band (proven CORE leg) through the Lucid sim for the first time (engine checked = nb_day).

## Round 64 - nb_prop.py: the noise band through the Lucid sim (cost 1.0 pt, 20 coin twins) -> PASSES the prop gate
Trades (pts per NQ after cost, 2011-16 | 17-22 | 23-24 | 25-26): plain -0.10 | +5.96 | +8.63 | +10.94 (t 3.28 / 2.22 / 1.27
recent), win 34-43 %, avg win 2x avg loss; hard 40: -0.11 | +6.30 | +7.83 | +10.90, worst -40. ~0.8 trades a day.
Lucid net per account (start 2020-22 | 23-24 | 25) vs coin 95th:
  Flex hard 40 1 MNQ +909 | +1333 | +258 (95th +369 | +504 | +349) 2/3; 2 MNQ +306 | +517 | +386 2/3 -> PASS
  Pro  hard 40 1-3 MNQ 2/3 each -> PASS; plain Pro 1-2 / Flex 1-3 2/3 -> PASS.
Red flags: every Pro account started in 2025 = -81 (payout 0 %); Flex 2025 positive. 2011-16 ~0. 2025-26 t only 1.3-1.5.
Hypothesis to test: Pro's 40 % consistency rule vs few, large trend wins. -> nb_prop2.py (why 2025, year by year, plateau).

## Round 65 - nb_prop2.py: noise band on Lucid - why 2025, year by year, plateau -> PASSES all three
Why Pro failed in 2025: Pro 1 MNQ start 2024 funded 95 % but payout 2 %; start 2025 36 % / 0 % -> the 40 % per-cycle
consistency rule blocks a rule with few, large wins (confirmed). Flex (no funded consistency): every start year 2018-25
pays except 2019 (0 % funded, -68 = a chop year: every account fails).
Flex 1 MNQ hard 40 by start year (net | coin mean): 18 +519 (-42) 19 -68 (+22) 20 +1029 (+97) 21 +356 (+63)
22 +1344 (+496) 23 +694 (+195) 24 +1970 (+11) 25 +258 (-40) -> 7/8 above coin -> PASS; Flex 2 MNQ 7/8 -> PASS.
Plateau Flex 1 MNQ (start 2020-22 | 23-24 | 25 vs coin 95th): hard 30 2/3, hard 40 3/3, hard 60 2/3, hard 80 2/3,
hard 40 at cost 2.0 2/3 -> PASS everywhere. 2025 starts are the weak cell (only hard 40 beats the 95th there).
Status: CANDIDATE for the bot = noise band final rule, Lucid Flex 25K, 1 MNQ, hard stop 40 pts, flat 15:55.
Next: nb_prop3.py - execution lag 1/2/5 min, and the real plan (one Flex account at a time 2018-26 vs coin).

## Round 66 - nb_prop3.py: execution lag + the real plan (one Flex account at a time)
Execution lag, Flex 1 MNQ hard 40 (net, start 2020-22 | 23-24 | 25 vs coin 95th):
  lag 1 +909 | +1333 | +258 (3/3 PASS) | lag 2 +545 | +73 | -68 (1/3) | lag 5 +271 | +101 | -68 (0/3) -> FRAGILE:
  one minute late already fails the prop gate.
Real plan 2018-26 (buy one Flex, replace when blown / done): bought 12 accounts ($816), net +$11,661; years 2018 +1,781,
2019 -68, 2020 +946, 2021 +342, 2022 +5,501, 2024 +3,364, 2026 -204 (2023 / 2025: accounts carried over, nothing bought).
Coin plan: mean +$642, 95th +$2,705 -> PASS. Losing years 2.
Verdict: the plan beats chance by a wide margin, BUT the edge needs the fill within the first minute after the
half-hour check -> nb_prop4.py: which side (entry / exit) loses, and is the xx:00 / xx:30 clock itself fragile?

## Round 67 - nb_prop4.py: lag split + clock shift for the noise band prop version
Lag (pts per NQ trade after cost, 2017-22 | 23-24 | 25-26 | t 2017-26): base +6.30 | +7.83 | +10.90 | t 4.22;
entry +1 min +5.20 | +3.80 | +0.66 (t 2.92); entry +4 min ... -3.95 (t 1.94). Exit lag 2-5: no change (t 4.21-4.28).
-> the edge sits in the ENTRY minute. A bot fills ~2 s after the bar close = the base case (the user's point, correct).
Clock shift (whole schedule -2..+2 min): t +4.53 / +3.77 / +4.22 / +3.41 / +2.01 -> gate (-1 and +1 t >= 2) PASS.
BUT 2025-26 per trade: -2 +1.81 | -1 +0.36 | 0 +10.90 | +1 -1.35 | +2 -3.74 -> in the recent period only the exact
half-hour clock works; 2017-24 is robust at every shift. Expect live results nearer the neighbours (~breakeven 2025-26)
than the +10.9 of the exact clock. Flex 1 MNQ vs coin 95th: 2/3 at -2, -1, 0, +2; 1/3 at +1.
Verdict: PASS with a warning -> paper / one-account live test, not a scale-up. Pine: pine/noise_area.pine got the
prop hard stop (input, default 40 pts).

## Round 68 - nb_stats.py: the noise band prop version (hard 40, cost 1.0, 1 MNQ) year by year
~200-250 trades a year (0.8 a day), win 26-43 %, R:R 1.7-3.8. Net per MNQ: 2011-17 about flat (-438..+308 a year);
2018-26 +$2,271..+$5,420 a year except 2019 (-$618). 2017-26 +$31,280, win 35 %, avg win +73 / loss -28 pts.
Streaks: longest losing 24 (2011), 16 (2022), 8-12 in most years; 2017-26: 83 runs of 5+ losses, 27 of 8+, 13 of 10+.
Max drawdown per MNQ: -$2,033 (2017-26); single years -$600..-$1,618 -> LARGER than Lucid's $1,000 max loss at 1 MNQ:
this is why ~half of the accounts blow (round 66 plan: 6 of 12 paid).
Concentration: 2025 best trade +$3,746 (April 2025 tariff swing) = 69 % of 2025's net; 2026 best +$1,838.

## Round 69 - nb_time.py: time to pass and to the first payout (Lucid Flex, noise band hard 40, trading days)
1 MNQ, all starts 2017-25: pass eval 64 % in median 81 days (25-75 %: 48-129) ~4 months; first payout 51 % after
median 162 days (109-211) ~7.7 months; first payout $564 avg. 2 MNQ: pass 46 % in 44 days (~2 months); first payout
32 % after 80 days (~4 months); $637. By start year: 2019 0 % (every account dies), 2025 only 12 % (1 MNQ) / 11 % (2 MNQ)
but fast when it works (41 / 72 days, $900). 2022-23 1 MNQ: payout in ~92-96 days (~4.5 months).
Verdict: slow money - ~8 months to a first ~$560 at 1 MNQ; 2 MNQ halves the time but fewer accounts get there.

## Round 70 - algo4.py: can Asia (limit) / the noise band upgrade the live Algo at REALISTIC costs (1.0 pt)? -> NO
Legs (Sharpe 2012-22 | 23-24 | 25-26): RDM +0.63 | +0.94 | +1.34 · Gotobi +1.82 | +0.83 | +1.70 · ASIA (limit) +0.75 |
+0.88 | +0.23 · NB (1.0 pt) +0.82 | +1.71 | +1.00. Correlations ~0 except RDM/NB +0.42.
Books: OLD 1.61 | 0.83 | 2.09 (1.58, DD -16.6 %, costs x2 1.42) · A +ASIA 1.39 | 1.24 | 1.89 (DD -11.8 %) ·
B +ASIA+NB 1.54 | 1.93 | 1.87 (1.64, DD -8.9 %) · C +NB 1.65 | 1.62 | 1.87 (1.67, DD -10.8 %).
Gate: all three lose 2025-26 to OLD and lose at costs x2; bootstrap 19 / 68 / 78 % (< 90 %) -> The Algo stays OLD.
Round 59's CORE + ASIA 2.01 used 0.5-pt costs and the market-entry Asia leg; at realistic costs the gain disappears.
What the candidates DO give: max drawdown -16.6 % -> -8.9..-11.8 %. Not a passed test (the gate was set on Sharpe);
B / C stay paper candidates (round 44 rule: join after 6 months of live paper if they beat OLD over the same days).

## Round 71 - algo5.py: everything reasonable into The Algo? (user, 2026-12-09) - written before the run
User: "put every good / reasonable strategy into the Algo". Rounds 54 (megabook) and 70 (algo4) already said no for
NB and the Asia limit leg; this round adds what the loop found since and decides once.
LEGS (realistic costs; x2 for G3): RDM-NQ (live) | GOTOBI (live, lab/trades.json) | NB-NQ (final rule, 1.0 pt) |
  ASIA-VXN (loop round 56: long 18:00 -> 03:00 when VXN pct > 67 %, 1.0 pt, all 7 checks) |
  near-misses, each its loop rule and chosen variant untouched (5 of 7 checks or close): R31 overnight exhaustion fade,
  R40 margin-call open (k 2, fell), R44 week-below-1-sigma Monday (k 1), R54 long the week after opex (booked on the
  week's last session), R58 month-end overnight.
BOOKS: OLD = RDM + GOTOBI | P = OLD + NB + ASIA-VXN (legs that passed a full test) | ALL = P + R31 R40 R44 R54 R58.
WEIGHTS: risk parity on each leg's PREVIOUS 252-day vol (not 60: the sparse legs trade 5-12 times a year and would
  have no vol in a 60-day window), book scaled to 10 % a year on its previous 60-day vol. OLD is rebuilt the same way,
  so every book is compared on one method.
GATE vs OLD (as round 70): G1 Sharpe above OLD in each of 2012-22, 2023-24, 2025-26 | G2 max drawdown not deeper |
  G3 costs x2 on every NQ leg: Sharpe 2012-26 above OLD at doubled costs | G4 paired 20-day block bootstrap: the book
  beats OLD in >= 90 % of 1,000 draws. ALL is chosen over P only if both pass and ALL's 2012-26 Sharpe is >= 0.10 higher.
Reported, not gated: OLD + each single leg (what each one adds), correlations, year by year.
Expectation written now: round 70 failed NB on 2025-26 and on doubled costs; P will likely fail the same way. The
near-misses are each more likely noise than not - ALL is the overfit trap this gate is built to catch.

### Round 71 result (2026-12-09) -> VOID: a weighting bug, found in the output, fixed before any verdict
Real run printed costs x2 Sharpe +0.26 for P, ALL and OLD+ASIA-VXN alike (OLD +1.42) - three books cannot share one
number unless one day dominates them. Cause (confirmed on fake data): the pre-registered rolling 252-day leg vol is ~0
after a quiet spell (ASIA-VXN had no trade in 2023), so its weight jumped up to 176 x its median and single nights
drove whole books. Every book number in that run is contaminated; none is used.
## Round 71b - the same books and the same gate, weights fixed (equal risk = 1 / each leg's 2012-19 daily std, as
## lab/book_build.py; book at 10 % on previous-60-day vol). Written before the re-run; its decision is final.
Seen before the fix and stated so the reader can weigh it: in the void run ALL looked best overall (Sharpe 1.97, DD
-11.0 %) but lost 2025-26 (1.32 vs 2.01); single legs that looked useful: NB (DD -17.7 -> -11.0 %), R54. The fix is to
the weighting only - legs, books, periods and gates are unchanged. The output now prints each book's biggest day.

### Round 71b result (2026-12-09) -> The Algo stays OLD; ALL becomes the paper candidate
Clean run (biggest book day 8.0-8.1 % on 2025-04-09 in all three books - no leg dominates).
Sharpe 2012-22 | 2023-24 | 2025-26 | 2012-26 | %/yr | max DD | costs x2:
  OLD +1.60 | +1.04 | +1.99 | +1.58 | +18.4 | -15.7 % | +1.42
  P   +1.85 | +1.70 | +1.77 | +1.82 | +22.2 | -10.0 % | +1.40  -> fail (G1 2025-26, G3 costs x2; bootstrap 92 %)
  ALL +2.20 | +2.73 | +1.61 | +2.19 | +27.8 | -10.3 % | +1.80  -> fail ONLY on G1: 2025-26 1.61 < 1.99 (bootstrap 100 %)
ALL beats OLD in 10 of 15 years but not in 2025 or 2026; R54 (-0.06) and R58 (-0.41) are negative in 2025-26.
Single legs on OLD: NB cuts the drawdown most (-15.7 -> -11.0 %), R40 -11.5 %, R54 -13.1 %; ASIA-VXN adds return, not
safety (-16.3 %).
Reading: the gate did its job - the 9-leg book is better over 15 years and worse in the newest two, which is exactly
the pattern of legs picked on the full history. FORWARD RULE (as rounds 44 / 70, fixed now): re-run algo5.py on data
to 2027-06-01; ALL replaces OLD only if, over 2026-12-01 .. 2027-06-01, ALL's Sharpe and its return both beat OLD's
AND its drawdown is no deeper. Six months is a weak test; it can only add to 15 years, not replace them.

## Round 72 - algo6.py: every combination OLD + any subset of the 7 extra legs (user, 2026-12-09) - written before the run
128 books (OLD + each subset of NB, ASIA-VXN, R31, R40, R44, R54, R58), weights and costs exactly as 71b.
CHOICE on 2012-22 only: the book with the highest 2012-22 Sharpe. JUDGE on 2023-26 (four years the choice never saw):
it replaces OLD only if ALL hold: J1 Sharpe 2023-26 above OLD's | J2 max drawdown 2012-26 no deeper than OLD's |
J3 costs x2: Sharpe 2012-26 above OLD's at doubled costs | J4 paired block bootstrap 2023-26: beats OLD in >= 90 %.
Also reported: does the 2012-22 ranking predict 2023-26 (rank correlation over the 128; share of the top 10 by 2012-22
that beat OLD in 2023-26)? If the ranking does not carry forward, choosing a combination is choosing noise.
Caveat written now: the near-miss legs were defined on 2012-26 data, so 2023-26 is not fully unseen for them.

### Round 72 result (2026-12-09) -> The Algo stays OLD (J4 88 % < 90 %) - the closest any upgrade has come
OLD: 2012-22 1.60 | 2023-26 1.54 | DD -15.7 % | costs x2 1.42.
Chosen on 2012-22: OLD + NB + ASIA-VXN + R31 + R40 + R54 + R58 (2.25) -> 2023-26 2.04 PASS | DD -8.0 % PASS | costs x2
1.79 PASS | bootstrap 2023-26 88 % FAIL.
Carry-forward: rank correlation 2012-22 vs 2023-26 +0.15 (WHICH combination wins is mostly noise) but 98 of 128 books
and 10 of the top 10 beat OLD in 2023-26 (THAT adding legs helps is not). Caveat: the near-miss legs were defined on
2012-26, so 2023-26 is not unseen for them.
Forward rule (extends 71b, fixed now): on data to 2027-06-01, the round 72 book replaces OLD if over 2026-12-01 ..
2027-06-01 its Sharpe and return beat OLD's and its drawdown is no deeper; if both it and ALL qualify, the round 72 book.

## Round 73 - algo7.py: the round 72 book re-tested on ES (data the choice never saw) - written before the run, 2026-12-09
User asked for a second test without the bootstrap. Same rules, every NQ leg run on ES instead (cost 0.5 pt per ES
round trip, x2 = 1.0); Gotobi unchanged. OLD-ES = RDM-ES + GOTOBI. BOOK-ES = OLD-ES + NB + ASIA-VXN + R31 + R40 + R54 +
R58 on ES. Weights and scaling as 71b.
CONFIRMED (replaces the bootstrap check of round 72) only if BOOK-ES beats OLD-ES on Sharpe in 2012-22 AND in 2023-26,
its max drawdown is no deeper, and at doubled costs its 2012-26 Sharpe is still higher. If CONFIRMED: the round 72 book
becomes The Algo (rounds 72 J1-J3 on NQ + this on ES). If not: the 2027-06 paper rule stands.

### Round 73 result (2026-12-09) -> NOT confirmed (costs x2 1.07 vs 1.08) - 3 of 4 on ES
ES 2011-26. OLD-ES 2012-22 1.48 | 2023-26 0.91 | 2012-26 1.32 | 15.0 %/yr | DD -20.7 % | costs x2 1.08.
BOOK-ES 1.80 | 1.34 | 1.68 | 20.5 %/yr | DD -11.1 % | costs x2 1.07. Every leg positive on ES over 2012-26.
Reading: on data the choice never saw the book wins both periods and halves the drawdown; at doubled costs it only
ties OLD (its extra edge is paid for by cheap execution - NB and R31 trade often). The open question is therefore
execution cost, which live trading measures directly. The 2027-06 paper rule stands; costs must be measured on it.

## Round 74 - algo8.py: walk-forward - choose the combination only from the past, year by year (user, 2026-12-09)
Written before the run. Legs and costs as 71b (NQ). Each year Y = 2016 .. 2026: leg weights = 1 / each leg's daily std
over 2012 .. Y-1 (nothing from Y or later); among the 128 books (OLD + any subset of the 7 extra legs) take the one with
the highest Sharpe over 2012 .. Y-1; trade it in Y. The years Y are chained into one walk-forward book. OLD is run the
same way (weights from the past only). The same procedure is repeated with costs x2 (choice and trading at x2).
CONFIRMS the upgrade only if the walk-forward book beats walk-forward OLD on Sharpe 2016-26 AND on 2023-26, with a max
drawdown no deeper, AND at costs x2 its 2016-26 Sharpe is not below OLD's. Reported: the book chosen each year.
Limit written now: this removes the hindsight in CHOOSING the combination, not in DEFINING the near-miss legs.

### Round 74 result (2026-12-09) -> 3 of 4 again; fails only costs x2 (1.36 vs 1.42)
Walk-forward 2016-26: OLD 1.53 | 1.53 | 1.53, 18.0 %/yr, DD -16.1 %; book 1.81 | 1.71 | 1.99, 22.8 %/yr, DD -13.7 %.
Choice from the past only was STABLE: from 2020 on, every year picked OLD + NB + ASIA-VXN + R31 + R40 + R54 + R58 (the
round 72 book; R44 added once, 2025).
SYNTHESIS of rounds 72-74: three different tests (NQ 2023-26 unseen by the choice, ES unseen by everything, walk-forward
with no hindsight in the choice) give the same answer - better Sharpe and a smaller drawdown at 1 pt, a tie or slightly
worse at 2 pts. The upgrade is real if live execution costs stay near 1 pt per NQ round trip; that is now the only
open question, and only live (demo -> small real size) fills can answer it.

## Round 75 - algo_nano.py: The Algo v2 on a real $10,000 account (user, 2027-01-01) - written before the run
Whole E-nano Nasdaq contracts (NNQ, $0.20 a point; 10 NNQ = 1 MNQ) at today's price, $1.22 fee + 1 pt slippage a round
trip; Gotobi in spot FX with a $2 minimum per order. Legs, rules and weights as round 72 (rolls fixed 19 Dec 2026).
CHOICE on 2012-22 at $10,000: keep a leg if costs eat at most half of its gross profit. JUDGE the kept legs on 2023-26:
N1 Sharpe >= 1.0 | N2 max DD 2012-26 no deeper than -15 % | N3 Sharpe >= 0.7 at 2 pt slippage | N4 3 of 4 years up.
Limits: the legs were defined on 2012-26; opposite orders are not netted; the fees are second-hand (Aug 2026).

### Round 75 result (2027-01-01, PC run) -> FAIL on N1 only (Sharpe 2023-26 0.89 < 1.0); 3 of 4
$10,000, 10 % vol. Kept: RDM, ASIA-VXN, R31, R40, R54, R58. Dropped: Noise Band (costs eat 50 %, on the line; net +303 /
+366 $ a year) and Gotobi 3 pairs (176 %: +644 gross -> -492 net, the $2 minimum). USDJPY alone had no row in the output.
Sharpe 2012-22 | 2023-26 | %/yr | 23-26 %/yr | max DD:
  any size, 1 pt (the research)  2.62 | 1.93 | 27.9 | 22.4 |  -7.7
  all 8 legs, real costs         1.01 | 0.34 | 10.0 |  4.3 | -15.9
  kept legs, real costs          1.31 | 0.89 | 14.0 | 10.1 |  -9.5   (2 pt slippage: 2023-26 0.82)
Kept legs by account: $15k 1.05, $25k 1.00, $50k 1.06, $100k 1.19 - size alone does not bring the research book back; the
loss is mostly Gotobi and the Noise Band. 2026 is negative (-$242). R58 is negative in 2023-26 (-$128 a year net).

### Round 75 addendum (2027-01-01, reported, not judged) - all 8 legs, real costs, by account size
Account: Sharpe 2012-22 | 2023-26 | 23-26 %/yr | max DD. $10k 1.01 | 0.34 | 4.3 | -15.9 ; $25k 1.64 | 0.92 | 10.7 | -10.4 ;
$50k 1.94 | 1.28 | 14.9 | -9.1 ; $75k 2.13 | 1.43 | 16.6 | -8.6 ; $100k 2.26 | 1.58 | 18.3 | -8.0 ; $150k 2.35 | 1.68 | 19.5 | -8.0 ;
$300k 2.42 | 1.73 | 20.1 | -8.0. Research (any size, 1 pt): 2.62 | 1.93 | 22.4 | -7.7. About $100k keeps 82 % of the 2023-26 return.

## Round 76 - ftmo_lab.py: our own intraday legs under the FTMO 2-Step rules (user, 2027-01-01) - written before the run
Data: HistData NSXUSD 1-minute (Nasdaq CFD-like index, New York clock) 2015-01 .. 2026-11, no volume (VWAP = plain average).
Legs, rules untouched: NB (noise band final), RDM, RDM10 (stop 0.15 ATR, 10R), R31 (overnight fade to 12:00), LATE (Gao 15:30).
Each leg gets a stop (fraction of price) so the risk per trade is fixed. FOMC days are skipped (funded news rule).
Rules: $626, +10 % then +5 %, 4 trading days each, 5 % daily, 10 % static, payout every 10 trading days, 80 %, fee refunded with the
first payout, balance back to start. One account at a time; a dead one is replaced the next day. Year = 252 days.
Policy grid: risk per trade 0.5-2 % in the test and 0.25-2 % when funded, fixed (no doubling), day stop after -2 % / none.
CHOICE on starts 2015-19 (years ending by 2020): highest share of winning years among settings that buy <= 4 tests a year on average
(more = "account rolling"); tie -> median. JUDGE on starts 2021 .. 2025-11. Cost 1.0 bp a round trip + 0.5 bp on stops.
PASS: F1 net mean above the 95th pct of 40 coin twins (same minutes, random side) | F2 >= 60 % winning years |
F3 median > 0 at double cost | F4 mean still > 0 when 1 payout in 4 is refused and the account closed.
LIMITS: the legs were found on data that overlaps the judge years (futures, to 2026), so this is not fully unseen.
### Round 76 result (2027-01-01, cloud run) -> PASS on FTMO 2-Step (4 of 4); FAIL on FTMO 1-Step
Two bugs fixed before the verdict, the gate untouched: accounts near the floor never died (risk shrank for ever), and with two
trades open the day stop knew the first one's result early. Chosen on 2015-19: NB (stop 0.20 %) + RDM (stop 0.50 %), risk 2 % in
the test, 0.75 % funded, day stop after -2 %. Judge 2021-26, one $100k account at a time, a year: median +$31.4k, mean +$29.2k
(coin 95th +$20.1k, mean +$10.2k), 4.8 tests, most money in: median $1,252, p90 $3,756. First payout after a median 52 days.
Double cost median +$12.1k (88 % up) | one minute late +$8.5k (82 %) | 1 payout in 4 refused +$8.7k (78 %) | half refused -$0.5k (48 %).
ftmo_check.py, a second simulator minute by minute with floating loss: median +$29.4k. Shuffled 10-day blocks: 94-96 % of years up,
p10 about +$5k. Calmer 1 % / 0.5 %, not the chosen one: median +$15.9k, 2.6 tests.
LIMITS: both legs were found on data that overlaps 2021-26; index data, not FTMO quotes; ~5 tests a year may count as account
rolling; the $626 fee comes from the Coin Flip Lab file. Next: free trial / demo on FTMO's own feed before any fee.

## Round 77 - ftmo_verify.py: try to kill round 76 (user, 2027-01-01) - written before the run
The setting is frozen (NB stop 0.20 % + RDM stop 0.50 %, 2 % test / 0.75 % funded, day stop 2 %). Nothing may be re-tuned here.
V1 look-ahead: change every price after an entry -> entry and side must not change (0 differences).
V2 fake market: same candles, random up / down -> average R per trade of each leg must be <= +0.02 (the engine invents nothing).
V3 S&P 500 2015-26, same setting: mean above its own coin 95th. V3b DAX (09:00 Berlin = the open): same, reported.
V4 Nasdaq 2011-14, never used in round 76: mean above its own coin 95th.
V5 neighbours (stops, risks, day stop, whole clock -2..+2 minutes): >= 80 % with a median year > 0 on 2021-26.
V6 without the 10 best days of 2021-26: median > 0. V7 choose on 2021-26, judge on 2015-20 (the other way round): median > 0.
V8 reported: rank of the setting among all 4,620 in 2021-26 (the best of them after the fact = overfit, not a promise).
Realistic case, reported: half the entries one minute late, cost 1.5 bp, 1 payout in 10 refused.
### Round 77 result (2027-01-01) -> every gate passes (V1-V7); the DAX (reported) fails
V1 0 differences in 252 entries | V2 fake market NB -0.046 R, RDM -0.033 R | V3 S&P median +$17.5k, mean +$19.4k vs coin 95th +$9.1k |
V3b DAX mean +$6.3k vs +$8.1k: no edge there | V4 Nasdaq 2011-14 median +$27.2k, mean +$25.1k vs +$9.0k | V5 99 % of 72 neighbours up |
V6 without the 10 best days +$7.2k, without 20 +$2.3k | V7 the other way round +$33.2k | V8 beats 95 % of the 4,620 settings; the best
after the fact is +$54.5k (an overfit number, not used); rank correlation between the periods +0.83.
Realistic case: median +$11.6k, mean +$14.8k, 87 % of years up, p10 -$1.4k, 8.1 tests a year, money in median $1.9k, p90 $5.0k.
Weak points: cost 3 bp halves the winning years to 56 %; the year rests on few big days; V4 is not fully unseen for RDM
(its rule was found on 2012-19) and both rules had been tried on ES before, with other stops.

## Round 78 - ftmo_firms.py: the frozen setting on the other firms' rules (reported, no gate; user, 2027-01-02)
Numbers in ftmo_firms_results.txt. All static-loss 2-step firms land close together; FTMO 1-Step loses. The choice is therefore made by
the bot rules, not by the money: FTMO allows bots in writing, Alpha Capital and FundedNext ($50k+) forbid full automation,
FundingPips, Hola Prime and Crypto Fund Trader were only checked on third-party pages. Not modelled: Hola's 3 winning days of $500
before a payout, FundingPips' floating-loss warnings. Firm rules come from the Coin Flip Lab file.

## FTMO support's answer (3 Jan 2027)
- EAs are allowed; high-frequency ones are not. An EA of your own is advised; a third-party bot risks refusal if its users together pass the cap.
- Maximum capital allocation: $400,000 per trader OR per strategy.
- Each phase is reviewed; strategies and position sizes are not approved in advance.
- Guideline: risk per trade idea up to 1.5 %, margin per trade idea up to 20 %. Their blog says 1-1.5 % is "a best practice and not a restriction", and
  that traders are normally warned first.
Open before a test is bought: our frozen plan risks 2 % in the test (0.75 % funded is inside the guideline). Re-run at 1.5 % and 1 %, and count NB + RDM
open together on the same side as ONE idea. Check the margin on US100.cash. Not run yet.
Second half of the answer: if risk management worries them they may contact the trader and "take appropriate steps". "Consistently risking a significant
portion of the Maximum Daily Loss on individual trade ideas" counts as unsustainable and high-risk. Our 2 % is 40 % of the 5 % daily loss, on every
trade, so plan for 1.5 % at most (30 %), better 1 % (20 %). Spread: variable, no fixed number, widest at news and rollover, the same on all account
types; live at ftmo.com/en/symbols. So our cost gate (<= 4 points good, > 6 stop) still has to be measured by us.
