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
