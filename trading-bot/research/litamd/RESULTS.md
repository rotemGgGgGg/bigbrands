# LIT AMD indicator as a strategy - verdict: NO EDGE (23 Dec 2026)

Big test on the PC (litamd_big.py), Databento NQ 1-min 2011-01-02 -> 2026-11-27 (5.4 M bars), 140 combos
(1m/5m chart x 7 filters x 10 exits incl. partials / runners / trails / BE / time stop), $15 costs per NQ-equivalent.

| test | trades | win | avg / trade | total | maxDD |
|---|---|---|---|---|---|
| walk-forward 12m pick -> 3m blind (honest number) | 1,702 | 31% | -$21 (-0.30R) | -$36,106 | $43,934 |
| fixed split: picked 5m longs 2R on 2011-2020, judged 2020-2026 | 302 | 27% | -$37 | -$11,050 | $17,455 |
| baseline 1m all signals 2R, 2020-2026 | 4,468 | 29% | -$18 | -$81,395 | $92,080 |

Baseline lost in 15 of 16 years (2022: +$1,080). Lost in up months AND down months, longs AND shorts.
Placebo: random entries lose even more (-$423k median) - the signals are less bad than random, not good.
The 2-month result (Oct-Dec 2026, shorts +$14k) was a falling market plus luck across 136 combos.

## Scale-in / scale-out by signal (scaling.py, PC run, 2011-2026)
User's rules (1m, RTH, add 1 MNQ with the signal, take 1 off against, 4 against in a row = flip, cap 10): -$115,808,
2 of 16 years positive. Placebo with the same signal times and RANDOM directions: median -$22,545 (= costs); random beats
the real directions 100 % of 200 runs -> on 1m RTH the signal direction is reliably WRONG (~$90k worse than random).
24h versions with small caps made +$31k..+$64k: NQ's 16-year up-drift held 97 % of the time, not the signal.
Next: `python scaling.py fade` and `python litamd_big.py fade` = do the opposite of every signal (same rules / same risk).

## FADE (do the opposite) - PC run 2011-2026
- Scale-in fade, 1m RTH: every version positive, +$48k..+$67k, maxDD $14k..$22k, 6-8 of 16 years positive.
  User's rules faded (4 in a row, cap 10): +$57,788; placebo (random directions, same times) median -$22,545, 95th +$12,002
  -> beaten 100 % of runs. BUT: 2011-2017 negative every year, 2018+ mostly positive, 2025 alone = +$37,006 (64 % of it).
- Bracket fade (stop + target, litamd_big fade): walk-forward -$25,790, out-of-sample -$5,415, baseline -$77,860 -> fails.
- Reading: the signal's direction really is informative (reliably wrong), but the profit only shows with averaging-in and
  no stop, it is concentrated in 2025, and a $14k+ drawdown does not fit a 25K Apex ($1,000 room). Not tradeable as is.
