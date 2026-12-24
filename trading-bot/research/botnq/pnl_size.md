# Why does his profit per trade change? (24 Dec 2026)

| day | his $ | account | trades (rule, or his chart) | $ per trade | 5-day range | best move in 60 s, per trade |
|---|---|---|---|---|---|---|
| 2026-11-02 | 167.50 | eval | 4 | 42 | 513 | 6, 16, 17, 3 |
| 2026-11-03 | 184.50 | eval | 2 | 92 | 562 | 17, 5 |
| 2026-11-04 | 113.00 | eval | 2 | 56 | 525 | 21, 12 |
| 2026-11-05 | 469.00 | eval | 3 | 156 | 687 | 6, 104, 50 |
| 2026-11-06 | 63.00 | eval | 2 | 32 | 965 | 43, 30 |
| 2026-11-09 | 1,096.50 | eval | 2 | 548 | 924 | 33, 15 |
| 2026-11-10 | 432.50 | eval | 2 | 216 | 1044 | 25, 20 |
| 2026-11-11 | 734.50 | eval | 2 | 367 | 1077 | 8, 18 |
| 2026-11-12 | 570.50 | eval | 3 | 190 | 971 | 18, 36, 12 |
| 2026-11-13 | 529.00 | eval | 3 | 176 | 749 | 1, 25, 10 |
| 2026-11-16 | 246.00 | eval | 1 | 246 | 803 | 14 |
| 2026-11-17 | 124.50 | eval | 2 | 62 | 649 | 15, 14 |
| 2026-11-19 | 196.00 | eval | 2 | 98 | 692 | 10, 5 |
| 2026-11-20 | 640.00 | eval | 3 | 213 | 821 | 8, 16, 12 |
| 2026-11-23 | 3,647.78 | eval | 1 | 3,648 | 948 | 351 |
| 2026-11-24 | 525.56 | live | 2 | 263 | 1091 | 24, 19 |
| 2026-11-25 | 290.56 | live | 2 | 145 | 1121 | 6, 23 |
| 2026-11-30 | 336.30 | live | 2 | 168 | 871 | 3, 37 |
| 2026-12-01 | 217.78 | live | 2 | 109 | 677 | 11, 40 |
| 2026-12-02 | 267.78 | live | 2 | 134 | 601 | 10, 46 |

Models: 46,305. Score = typical miss factor of the day's dollars, one free size per account (1.00 = perfect; every day must be a winner).

## all 20 days: his dollars alone vary by a factor of 2.52; models with every day positive 1%

| family | best model | miss factor | shuffled dollars fit as well |
|---|---|---|---|
| any | trail 2/2, delay 5 s, adds -1 x 5, size ~ 5-day range | 2.26 | 29% |
| fixed / scaled target | adr 0.5/0, delay 0 s, adds +0 x 0, size ~ 5-day range | 2.44 | 47% |
| trailing stop | trail 2/2, delay 5 s, adds -1 x 5, size ~ 5-day range | 2.26 | 12% |
| time or bar close | sec 1/0, delay 0 s, adds +0 x 0, same size | 8103.08 | 100% |
| no adds | adr 0.5/0, delay 0 s, adds +0 x 0, size ~ 5-day range | 2.44 | 38% |
| adds with the move | trail 2/1, delay 5 s, adds +2 x 10, size ~ 5-day range | 2.46 | 11% |
| adds against | trail 2/2, delay 5 s, adds -1 x 5, size ~ 5-day range | 2.26 | 24% |
| same size | trail 2/2, delay 5 s, adds -1 x 5, same size | 2.34 | 28% |
| size ~ 5-day range | trail 2/2, delay 5 s, adds -1 x 5, size ~ 5-day range | 2.26 | 16% |
| size ~ 1 / 5-day range | trail 2/2, delay 5 s, adds -1 x 5, size ~ 1 / 5-day range | 2.60 | 64% |
| size ~ range width | trail 2/2, delay 5 s, adds -1 x 5, size ~ range width | 2.29 | 16% |
| size ~ 1 / range width | adr 0.5/0, delay 0 s, adds +0 x 0, size ~ 1 / range width | 2.78 | 81% |

   delay=5.0 ex=trail a=2.0 b=2.0 adds=-1 gap=5 size=size ~ 5-day range | implied size per day, relative: 11-02 0.73 11-03 1.00 11-04 1.56 11-05 1.97 11-06 0.09 11-09 3.62 11-10 1.26 11-11 1.23 11-12 0.52 11-13 0.82 11-16 0.49 11-17 0.23 11-19 1.26 11-20 0.65 11-23 2.25 11-24 1.27 11-25 1.00 11-30 0.83 12-01 0.81 12-02 1.17

   delay=5.0 ex=trail a=2.0 b=2.0 adds=-1 gap=5 size=size ~ range width | implied size per day, relative: 11-02 1.12 11-03 1.24 11-04 0.48 11-05 0.92 11-06 0.08 11-09 2.50 11-10 1.35 11-11 2.19 11-12 0.78 11-13 0.99 11-16 0.75 11-17 0.18 11-19 1.25 11-20 0.66 11-23 2.68 11-24 1.01 11-25 0.94 11-30 1.23 12-01 0.70 12-02 1.50

   delay=5.0 ex=trail a=2.0 b=2.0 adds=-1 gap=5 size=same size | implied size per day, relative: 11-02 0.52 11-03 0.79 11-04 1.15 11-05 1.90 11-06 0.13 11-09 4.69 11-10 1.85 11-11 1.86 11-12 0.70 11-13 0.86 11-16 0.55 11-17 0.21 11-19 1.22 11-20 0.75 11-23 2.99 11-24 1.94 11-25 1.57 11-30 1.01 12-01 0.77 12-02 0.99

## without 23 Nov: his dollars alone vary by a factor of 2.11; models with every day positive 2%

| family | best model | miss factor | shuffled dollars fit as well |
|---|---|---|---|
| any | fix 2/0, delay 5 s, adds -1 x 2, size ~ 5-day range | 1.82 | 10% |
| fixed / scaled target | fix 2/0, delay 5 s, adds -1 x 2, size ~ 5-day range | 1.82 | 6% |
| trailing stop | trail 2/2, delay 5 s, adds -1 x 5, size ~ 5-day range | 2.23 | 54% |
| time or bar close | sec 1/0, delay 0 s, adds +0 x 0, same size | 8103.08 | 100% |
| no adds | adr 0.5/0, delay 0 s, adds +0 x 0, size ~ 5-day range | 1.86 | 6% |
| adds with the move | adr 0.5/0, delay 0 s, adds +3 x 1, same size | 1.85 | 6% |
| adds against | fix 2/0, delay 5 s, adds -1 x 2, size ~ 5-day range | 1.82 | 8% |
| same size | adr 0.5/0, delay 0 s, adds +3 x 1, same size | 1.85 | 8% |
| size ~ 5-day range | fix 2/0, delay 5 s, adds -1 x 2, size ~ 5-day range | 1.82 | 5% |
| size ~ 1 / 5-day range | adr 0.5/0, delay 0 s, adds +3 x 1, size ~ 1 / 5-day range | 1.95 | 15% |
| size ~ range width | fix 2/0, delay 5 s, adds -1 x 2, size ~ range width | 2.04 | 19% |
| size ~ 1 / range width | adr 0.5/0, delay 0 s, adds +3 x 1, size ~ 1 / range width | 2.00 | 17% |

   delay=5.0 ex=fix a=2.0 b=0.0 adds=-1 gap=2 size=size ~ 5-day range | implied size per day, relative: 11-02 0.41 11-03 0.55 11-04 0.54 11-05 1.38 11-06 0.16 11-09 1.96 11-10 1.04 11-11 1.15 11-12 0.85 11-13 1.00 11-16 0.99 11-17 0.32 11-19 0.65 11-20 1.10 11-24 2.43 11-25 1.31 11-30 0.94 12-01 1.62 12-02 2.25

   delay=0.0 ex=adr a=0.5 b=0.0 adds=3 gap=1 size=same size | implied size per day, relative: 11-02 0.61 11-03 1.21 11-04 0.74 11-05 1.29 11-06 0.16 11-09 3.02 11-10 0.94 11-11 1.50 11-12 0.96 11-13 1.28 11-16 1.61 11-17 0.58 11-19 0.81 11-20 1.40 11-24 1.07 11-25 0.60 11-30 1.00 12-01 0.95 12-02 1.52

   delay=5.0 ex=fix a=2.0 b=0.0 adds=3 gap=1 size=size ~ 5-day range | implied size per day, relative: 11-02 0.43 11-03 0.87 11-04 0.55 11-05 1.23 11-06 0.20 11-09 3.03 11-10 1.06 11-11 1.74 11-12 1.00 11-13 1.27 11-16 1.56 11-17 0.49 11-19 0.79 11-20 1.36 11-24 1.28 11-25 0.66 11-30 0.98 12-01 0.82 12-02 1.30
## Reading
- $ per trade runs from $32 (6 Nov) to $548 (9 Nov) on one account, 17 times. An exact +3 on both trades of each day would need 5 MNQ on 6 Nov and 91 on 9 Nov,
  so a fixed target with a fixed size is out: the size, the points, or both change.
- Several parts per signal: on 2 Nov the calendar's win rate is below 100 % (blurred, 80 or 88 %). That needs at least 5 counted trades; the entry rule gives 4 signals.
  One of them lost and the day still made +$167.50, so that loss was small - not a full 60-point stop at the usual size. It fits split orders or adds, but does not say which.
- 23 Nov: the evaluation account shows +$3,647.78, the calendar $649.50. Price ran at most 94 points past the edge in his bar, so $3,647.78 took at least 19 MNQ.
- Search over exits, adds and size rules: no model explains the day dollars. Best miss factor 2.26 with 23 Nov (29 % of shuffled searches do as well), 1.82 without (10 %).
  Adds do not beat no adds clearly (1.82 against 1.86). The trailing stop is best with 23 Nov (12 %) and poor without it (54 %).
- Best lead, weak: target or size that grows with the 5-day range (5-6 % in its family, before counting the other families). The same lead came up on the same days before, so it is not a second proof.
- Limits: 2-10 Nov and 13 Nov use the rule's signals, not charted trades; 18 Nov is left out; the size may also have been changed by hand.
