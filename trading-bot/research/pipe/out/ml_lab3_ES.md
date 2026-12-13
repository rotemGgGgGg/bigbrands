ML LAB 3 ES | 54,255 decision points kept of 55,608 (2017-12-05 -> 2026-12-01) | 34 features
dropped: 777 dead-market points (half days), 24 contract-roll sessions (last: 2025-06-18, 2025-09-17, 2025-12-17, 2026-03-18, 2026-06-17, 2026-09-16)

## THE BOOK: 30 min, top 5 %, quarterly, seed 0   (not the book the checks were written for - a side look)
   model out of sample: AUC 0.513 (z +3.8)
   1,040 trades, win  52%, avg $ -2.58, net $  -2,680, Sharpe -0.71 (shuffled 95% -0.14) | Chrysos yr $   -409 | coin-flip sides 95% -0.37
   by year: 2022 $-2,431 2023 $+504 2024 $-359 2025 $-95 2026 $-298 | Chrysos year Sharpe -0.41
   gross edge by year (is it always there, or only now?): 2022: 235 trades, -1.32 pts = -3.19 bp (costs 1.81 bp) | 2023: 165 trades, +1.36 pts = +3.23 bp (costs 1.73 bp) | 2024: 228 trades, +0.43 pts = +0.80 bp (costs 1.38 bp) | 2025: 203 trades, +0.65 pts = +1.12 bp (costs 1.19 bp) | 2026: 209 trades, +0.46 pts = +0.63 bp (costs 1.01 bp)
   longs 87% of trades
   by quarter (10/20 green): 2022Q1 -833 2022Q2 -855 2022Q3 -73 2022Q4 -671 2023Q1 +229 2023Q2 +419 2023Q3 -291 2023Q4 +147 2024Q1 +156 2024Q2 -391 2024Q3 -362 2024Q4 +238 2025Q1 -148 2025Q2 +154 2025Q3 -117 2025Q4 +15 2026Q1 +129 2026Q2 -708 2026Q3 +209 2026Q4 +72

## 2 DOSE - gross points the model's way by confidence (all out-of-sample decision points; costs are 0.75 points a trade)
   least confident 50%  n 14,734  gross  -0.11 pts (day-t  +2.8)  after costs $  -4.28 a trade
   50-75%               n  7,363  gross  +0.30 pts (day-t  +0.1)  after costs $  -2.22 a trade
   75-90%               n  4,425  gross  +0.18 pts (day-t  -1.9)  after costs $  -2.86 a trade
   90-95%               n  1,473  gross  -0.18 pts (day-t  -1.3)  after costs $  -4.64 a trade
   95-98%               n    884  gross  +0.20 pts (day-t  -0.6)  after costs $  -2.73 a trade
   top 2%               n    590  gross  +0.05 pts (day-t  -0.8)  after costs $  -3.49 a trade

## 3 NEIGHBOURS - every top % x horizon (seed 0, quarterly)
   20 min top  2%:   406 trades, win  45%, avg $ -6.26, net $  -2,543, Sharpe -1.40 (shuffled 95% -0.20) | Chrysos yr $   -253
   20 min top  3%:   589 trades, win  47%, avg $ -5.39, net $  -3,174, Sharpe -1.32 (shuffled 95% -0.27) | Chrysos yr $    -25
   20 min top  4%:   771 trades, win  45%, avg $ -6.11, net $  -4,712, Sharpe -1.73 (shuffled 95% -0.56) | Chrysos yr $   -555
   20 min top  5%:   940 trades, win  46%, avg $ -4.63, net $  -4,352, Sharpe -1.43 (shuffled 95% -0.76) | Chrysos yr $   -688
   20 min top  6%: 1,188 trades, win  46%, avg $ -4.48, net $  -5,328, Sharpe -1.52 (shuffled 95% -0.89) | Chrysos yr $   -728
   20 min top  7%: 1,316 trades, win  47%, avg $ -4.11, net $  -5,413, Sharpe -1.51 (shuffled 95% -0.93) | Chrysos yr $   -911
   20 min top  8%: 1,523 trades, win  47%, avg $ -3.97, net $  -6,041, Sharpe -1.59 (shuffled 95% -0.96) | Chrysos yr $ -1,011
   20 min top 10%: 1,895 trades, win  47%, avg $ -3.59, net $  -6,800, Sharpe -1.69 (shuffled 95% -1.26) | Chrysos yr $   -876
   30 min top  2%:   440 trades, win  52%, avg $ -2.23, net $    -983, Sharpe -0.44 (shuffled 95% +0.16) | Chrysos yr $    -28
   30 min top  3%:   656 trades, win  52%, avg $ -3.61, net $  -2,367, Sharpe -0.81 (shuffled 95% -0.17) | Chrysos yr $   -320
   30 min top  4%:   808 trades, win  51%, avg $ -2.85, net $  -2,299, Sharpe -0.67 (shuffled 95% -0.12) | Chrysos yr $   -286
   30 min top  5%: 1,040 trades, win  52%, avg $ -2.58, net $  -2,680, Sharpe -0.71 (shuffled 95% -0.14) | Chrysos yr $   -409   <- THE BOOK
   30 min top  6%: 1,248 trades, win  51%, avg $ -2.60, net $  -3,241, Sharpe -0.73 (shuffled 95% -0.22) | Chrysos yr $   -620
   30 min top  7%: 1,476 trades, win  50%, avg $ -2.60, net $  -3,833, Sharpe -0.75 (shuffled 95% -0.26) | Chrysos yr $ -1,298
   30 min top  8%: 1,657 trades, win  50%, avg $ -2.02, net $  -3,341, Sharpe -0.64 (shuffled 95% -0.03) | Chrysos yr $   -960
   30 min top 10%: 1,986 trades, win  50%, avg $ -2.53, net $  -5,020, Sharpe -0.86 (shuffled 95% -0.12) | Chrysos yr $ -1,702
   45 min top  2%:   304 trades, win  44%, avg $ -8.79, net $  -2,673, Sharpe -0.91 (shuffled 95% +0.10) | Chrysos yr $    -93
   45 min top  3%:   471 trades, win  48%, avg $ -5.74, net $  -2,702, Sharpe -0.84 (shuffled 95% -0.06) | Chrysos yr $    148
   45 min top  4%:   612 trades, win  50%, avg $ -6.55, net $  -4,006, Sharpe -1.04 (shuffled 95% -0.12) | Chrysos yr $   -454
   45 min top  5%:   743 trades, win  51%, avg $ -6.50, net $  -4,828, Sharpe -1.10 (shuffled 95% -0.20) | Chrysos yr $   -838
   45 min top  6%:   879 trades, win  50%, avg $ -6.89, net $  -6,060, Sharpe -1.32 (shuffled 95% -0.43) | Chrysos yr $   -759
   45 min top  7%: 1,007 trades, win  51%, avg $ -4.89, net $  -4,926, Sharpe -1.02 (shuffled 95% -0.44) | Chrysos yr $   -610
   45 min top  8%: 1,135 trades, win  52%, avg $ -3.86, net $  -4,380, Sharpe -0.89 (shuffled 95% -0.37) | Chrysos yr $   -811
   45 min top 10%: 1,390 trades, win  51%, avg $ -3.90, net $  -5,416, Sharpe -0.97 (shuffled 95% -0.50) | Chrysos yr $ -1,193

## 4 FAMILY - the best of the 24 books when the model's sides are dealt to the wrong trades (one deal for all books, 1,000 deals)
   95th percentile of that best Sharpe +0.22 (median -0.20) | the book -0.71 -> family-wise p 0.989 | stricter, a separate shuffle per book: +0.32

## 5-6 OTHER WAYS TO TRAIN THE SAME MODEL (30 min, top 5 %)
   re-trained monthly : 1,032 trades, win  51%, avg $ -2.71, net $  -2,792, Sharpe -0.66 (shuffled 95% +0.07) | Chrysos yr $ -1,079
   seed 1             : 1,135 trades, win  49%, avg $ -4.97, net $  -5,641, Sharpe -1.14 (shuffled 95% -0.76) | Chrysos yr $ -2,092
   seed 2             : 1,034 trades, win  49%, avg $ -2.80, net $  -2,892, Sharpe -0.68 (shuffled 95% -0.23) | Chrysos yr $   -323
   seed 3             : 1,042 trades, win  52%, avg $ -1.65, net $  -1,722, Sharpe -0.41 (shuffled 95% -0.54) | Chrysos yr $     39
   seed 4             :   954 trades, win  50%, avg $ -4.11, net $  -3,925, Sharpe -0.90 (shuffled 95% -0.30) | Chrysos yr $ -1,485
   average of 5 seeds :   968 trades, win  49%, avg $ -4.54, net $  -4,392, Sharpe -1.09 (shuffled 95% -0.63) | Chrysos yr $ -1,279
   smaller trees (depth 2): 1,061 trades, win  51%, avg $ -2.59, net $  -2,751, Sharpe -0.71 (shuffled 95% -0.08) | Chrysos yr $    401 | AUC 0.513
   bigger trees (depth 5):   988 trades, win  47%, avg $ -3.96, net $  -3,911, Sharpe -1.05 (shuffled 95% -0.44) | Chrysos yr $   -770 | AUC 0.508
   straight-line model   : 1,111 trades, win  50%, avg $ -0.62, net $    -689, Sharpe -0.15 (shuffled 95% +0.05) | Chrysos yr $    205 | AUC 0.507

## 7 FILLS AND COSTS - the book's trades, entered differently
   at the next minute's open: avg $ -2.69, net $  -2,798, Sharpe -0.74 | Chrysos yr $   -412
   one whole minute late    : avg $ -2.87, net $  -2,982, Sharpe -0.85 | Chrysos yr $   -735
   costs x 1.5              : avg $ -4.45, net $  -4,624, Sharpe -1.22 | Chrysos yr $   -815
   costs x 2                : avg $ -6.32, net $  -6,569, Sharpe -1.71 | Chrysos yr $ -1,221

## 8 SPREAD OF THE PROFIT
   the 10 best trades made $1,556; without them the book nets $-4,236
   best: 2025-04-09 14:45 $+281 | 2026-09-03 10:45 $+165 | 2026-03-02 14:00 $+155 | 2023-02-14 09:30 $+154 | 2025-12-10 14:45 $+148
   contract-roll weeks (day 5-22 of Mar/Jun/Sep/Dec): 159 trades, net $-467, avg $-2.94 | other weeks: 881 trades, net $-2,212, avg $-2.51
   biggest 1-minute jumps inside a hold: 2025-04-09 14:15 0.62% $-84 | 2022-10-13 11:30 0.46% $-135 | 2022-01-26 15:15 0.39% $+65

## 9 LONG / SHORT
   longs 909: net $-1,585, avg $-1.74 | shorts 131: net $-1,095, avg $-8.36
   the same entries always long $-1,470, always short $-6,310; the book $-2,680
   by time of day: 09:30-10:30 n 112 $-645 | 10:30-12:00 n 257 $-2,390 | 12:00-14:00 n 363 $-233 | 14:00-16:00 n 308 $+588

## WHAT THE MODEL KNOWS (30 min)
   without momentum : AUC +0.0017 lower | its top-5% book: net $  -3,376, Sharpe -0.94
   without flags    : AUC +0.0014 lower | its top-5% book: net $  -3,198, Sharpe -0.86
   without calendar : AUC +0.0013 lower | its top-5% book: net $  -5,216, Sharpe -1.28
   without levels   : AUC +0.0010 lower | its top-5% book: net $  -3,484, Sharpe -0.76
   without vol      : AUC -0.0004 lower | its top-5% book: net $  -3,376, Sharpe -0.74
   without micro    : AUC -0.0007 lower | its top-5% book: net $  -3,337, Sharpe -0.93
   single features, AUC lost when shuffled out of sample: d_onl +0.0074, d_onh +0.0069, d_pdc +0.0040, d_vwap +0.0026, d_val +0.0016, r5 +0.0009, vol_reg +0.0008, r60 +0.0007, dom +0.0007, r15 +0.0007
   the rule in words - a small tree that imitates WHEN the book goes long (class 1) or short (class 0); r = move so far / yesterday's range:
      |--- d_vah <= -1.61
      |   |--- d_onl <= -1.41
      |   |   |--- class: 1
      |   |--- d_onl >  -1.41
      |   |   |--- volu <= 8.02
      |   |   |   |--- class: 0
      |   |   |--- volu >  8.02
      |   |   |   |--- class: 0
      |--- d_vah >  -1.61
      |   |--- since930 <= 1.35
      |   |   |--- tod <= 1252.50
      |   |   |   |--- class: 1
      |   |   |--- tod >  1252.50
      |   |   |   |--- class: 1
      |   |--- since930 >  1.35
      |   |   |--- class: 1
      leaves: n 43 long 84% avg $-12.40 | n 59 long 0% avg $+7.28 | n 41 long 17% avg $-21.21 | n 770 long 100% avg $-1.55 | n 76 long 91% avg $-0.11 | n 51 long 55% avg $-9.84

## VERDICT - the twelve checks
    1 SIDES      FAIL  Sharpe -0.71 vs shuffled-sides 95% -0.14 (p 0.681)
    2 DOSE       FAIL  top 5%: +0.14 pts (day-t -1.5) vs least confident half -0.11
    3 NEIGHBOURS FAIL  0/24 books make money; the four next to it: $-2,299, $-3,241, $-4,352, $-4,828
    4 FAMILY     FAIL  Sharpe -0.71 vs best-of-24 bar +0.22 (family-wise p 0.989)
    5 MONTHLY    FAIL  net $-2,792, Sharpe -0.66 vs its shuffled 95% +0.07
    6 SEEDS      FAIL  nets $-2,680, $-5,641, $-2,892, $-1,722, $-3,925; median Sharpe -0.71
    7 FILLS      FAIL  next open $-2,798, 1 min late $-2,982, costs x2 $-6,569
    8 SPREAD     FAIL  without the 10 best $-4,236; roll weeks carry $-467 of $-2,680
    9 NOT BETA   FAIL  book $-2,680 vs always long $-1,470 / always short $-6,310
   10 YEARS      FAIL  1/5 years > 0, 2022-25 together $-2,382
   11 TICKS      skipped (no data here)
   12 SISTER     skipped (no data here)
   0 of 10 pass -> NOT PROVEN - DEAD: it does not beat chance, or does not survive real fills   (failed: SIDES, YEARS, DOSE, NEIGHBOURS, FAMILY, MONTHLY, SEEDS, FILLS, SPREAD, NOT BETA)

## LUCIDFLEX 50K on the Chrysos year (245 days from 2025-12-12; per micro: $-409 net, a day $-1.7 +- 64)
   the Chrysos way, 1-minute bars (evaluation at N micros, funded at N/2, 1,000 reshuffles):
      2 micros: pass   0% in  97 d | funded lost   1% | 5 payouts   0% | paid avg $     6
      4 micros: pass   5% in  87 d | funded lost  73% | 5 payouts   0% | paid avg $   161
      6 micros: pass   8% in  60 d | funded lost  99% | 5 payouts   0% | paid avg $   323
      8 micros: pass   8% in  48 d | funded lost 100% | 5 payouts   0% | paid avg $   408
     10 micros: pass   8% in  42 d | funded lost 100% | 5 payouts   0% | paid avg $   477
   THE JOURNEY (1-minute bars): buy an evaluation ($127), re-buy on a fail, trade the funded account, 120 trading days. Money out within 40 / 60 / 90 days, and what is left after fees.
     eval/funded micros | reshuffled days: out by 40d  60d  90d | net at 120d (share > 0) | REAL order, every start day: out by 60d  90d | net
      2 /  1             |          0%   0%   0% | $   -155 (  0%)       |                    0%   0% | $   -127
      2 /  2             |          0%   0%   0% | $   -155 (  0%)       |                    0%   0% | $   -127
      4 /  2             |          0%   0%   0% | $   -258 (  0%)       |                    0%   0% | $   -265
      4 /  4             |          0%   0%   0% | $   -258 (  0%)       |                    0%   0% | $   -265
      6 /  3             |          0%   0%   1% | $   -334 (  2%)       |                    0%   0% | $   -375
      6 /  6             |          0%   0%   1% | $   -326 (  2%)       |                    0%   0% | $   -375
      8 /  4             |          0%   0%   1% | $   -392 (  3%)       |                    0%   0% | $   -376
      8 /  8             |          0%   1%   2% | $   -377 (  4%)       |                    0%   0% | $   -376
     10 /  5             |          0%   0%   2% | $   -465 (  4%)       |                    0%   0% | $   -532
     10 / 10             |          0%   1%   3% | $   -444 (  5%)       |                    0%   0% | $   -532
     15 /  7             |          0%   1%   3% | $   -639 (  4%)       |                    0%   0% | $   -537
     15 / 15             |          0%   2%   3% | $   -624 (  5%)       |                    0%   0% | $   -556
     20 / 10             |          0%   1%   3% | $   -745 (  5%)       |                    0%   0% | $   -473
     20 / 20             |          0%   2%   3% | $   -732 (  5%)       |                    0%   0% | $   -453
     for scale - the same days with the average taken out (no edge), 6 / 6: out by 60d 0%, 90d 2%, net $-274 (5% > 0)
   every calendar year in its REAL order (1-minute bars, 6 / 6 micros, every start day with 120 days after it):
     2022: per micro $-2,431 | out by 60d   0%, 90d   0% | net at 120d $   -538 (0% of starts > 0)
     2023: per micro $+504 | out by 60d   0%, 90d   0% | net at 120d $   -185 (3% of starts > 0)
     2024: per micro $-359 | out by 60d   0%, 90d   0% | net at 120d $   -298 (0% of starts > 0)
     2025: per micro $-95 | out by 60d   0%, 90d   0% | net at 120d $   -181 (0% of starts > 0)
     2026: per micro $-298 | out by 60d   0%, 90d   0% | net at 120d $   -373 (0% of starts > 0)
