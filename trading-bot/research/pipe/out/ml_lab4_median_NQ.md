ML LAB4 MEDIAN NQ | label: beats the usual drift | 53,727 decision points kept of 55,536 (2017-12-05 -> 2026-11-27) | 34 features
dropped: 777 dead-market points (half days), 43 contract-roll sessions (last: 2025-09-18, 2025-12-17, 2026-03-18, 2026-06-17, 2026-06-22, 2026-09-16)

## THE BOOK: 30 min, top 5 %, quarterly, seed 0
   model out of sample: AUC 0.519 (z +5.6)
     901 trades, win  52%, avg $  0.10, net $      93, Sharpe +0.01 (shuffled 95% +0.33) | Chrysos yr $   -409 | coin-flip sides 95% +0.41
   by year: 2022 $-946 2023 $+662 2024 $+1,692 2025 $-1,226 2026 $-89 | Chrysos year Sharpe -0.25
   gross edge by year (is it always there, or only now?): 2022: 159 trades, -1.86 pts = -0.74 bp (costs 0.87 bp) | 2023: 167 trades, +3.10 pts = +2.26 bp (costs 0.79 bp) | 2024: 186 trades, +5.67 pts = +2.78 bp (costs 0.58 bp) | 2025: 151 trades, -2.94 pts = -1.56 bp (costs 0.50 bp) | 2026: 238 trades, +0.93 pts = +0.30 bp (costs 0.40 bp)
   longs 41% of trades
   by quarter (11/20 green): 2022Q1 -1,772 2022Q2 +315 2022Q3 +595 2022Q4 -84 2023Q1 +206 2023Q2 +302 2023Q3 +56 2023Q4 +98 2024Q1 -885 2024Q2 +1,179 2024Q3 +616 2024Q4 +782 2025Q1 -483 2025Q2 -341 2025Q3 -198 2025Q4 -205 2026Q1 +234 2026Q2 -780 2026Q3 +609 2026Q4 -152

## 2 DOSE - gross points the model's way by confidence (all out-of-sample decision points; costs are 1.12 points a trade)
   least confident 50%  n 14,638  gross  +0.21 pts (day-t  +0.5)  after costs $  -1.83 a trade
   50-75%               n  7,319  gross  +1.92 pts (day-t  +3.3)  after costs $  +1.61 a trade
   75-90%               n  4,391  gross  +0.38 pts (day-t  +0.6)  after costs $  -1.47 a trade
   90-95%               n  1,465  gross  +0.99 pts (day-t  -0.1)  after costs $  -0.26 a trade
   95-98%               n    878  gross  +3.53 pts (day-t  +0.7)  after costs $  +4.83 a trade
   top 2%               n    586  gross  +1.38 pts (day-t  +0.3)  after costs $  +0.52 a trade

## 3 NEIGHBOURS - every top % x horizon (seed 0, quarterly)
   20 min top  2%:   438 trades, win  53%, avg $  2.26, net $     991, Sharpe +0.28 (shuffled 95% +0.34) | Chrysos yr $     52
   20 min top  3%:   646 trades, win  52%, avg $  0.11, net $      72, Sharpe +0.02 (shuffled 95% +0.34) | Chrysos yr $    165
   20 min top  4%:   836 trades, win  51%, avg $ -0.87, net $    -731, Sharpe -0.16 (shuffled 95% +0.21) | Chrysos yr $    581
   20 min top  5%: 1,069 trades, win  51%, avg $ -0.37, net $    -398, Sharpe -0.08 (shuffled 95% +0.08) | Chrysos yr $  1,059
   20 min top  6%: 1,261 trades, win  51%, avg $  1.33, net $   1,682, Sharpe +0.27 (shuffled 95% +0.10) | Chrysos yr $  2,228
   20 min top  7%: 1,445 trades, win  50%, avg $  0.05, net $      75, Sharpe +0.01 (shuffled 95% +0.10) | Chrysos yr $  1,410
   20 min top  8%: 1,654 trades, win  50%, avg $  0.00, net $       7, Sharpe +0.00 (shuffled 95% +0.17) | Chrysos yr $  1,593
   20 min top 10%: 2,071 trades, win  51%, avg $  0.94, net $   1,950, Sharpe +0.24 (shuffled 95% +0.13) | Chrysos yr $  2,395
   30 min top  2%:   391 trades, win  52%, avg $  3.27, net $   1,278, Sharpe +0.36 (shuffled 95% +0.48) | Chrysos yr $    645
   30 min top  3%:   546 trades, win  51%, avg $  0.74, net $     404, Sharpe +0.09 (shuffled 95% +0.41) | Chrysos yr $   -171
   30 min top  4%:   698 trades, win  52%, avg $  2.50, net $   1,744, Sharpe +0.33 (shuffled 95% +0.34) | Chrysos yr $    645
   30 min top  5%:   901 trades, win  52%, avg $  0.10, net $      93, Sharpe +0.01 (shuffled 95% +0.33) | Chrysos yr $   -409   <- THE BOOK
   30 min top  6%: 1,099 trades, win  52%, avg $ -0.60, net $    -655, Sharpe -0.09 (shuffled 95% +0.27) | Chrysos yr $   -404
   30 min top  7%: 1,273 trades, win  51%, avg $ -3.17, net $  -4,039, Sharpe -0.46 (shuffled 95% +0.27) | Chrysos yr $   -847
   30 min top  8%: 1,522 trades, win  52%, avg $ -1.45, net $  -2,210, Sharpe -0.24 (shuffled 95% +0.32) | Chrysos yr $    713
   30 min top 10%: 1,969 trades, win  52%, avg $ -0.50, net $    -980, Sharpe -0.09 (shuffled 95% +0.08) | Chrysos yr $  2,028
   45 min top  2%:   263 trades, win  48%, avg $ -5.09, net $  -1,338, Sharpe -0.24 (shuffled 95% +0.56) | Chrysos yr $  1,359
   45 min top  3%:   386 trades, win  51%, avg $ -3.58, net $  -1,382, Sharpe -0.22 (shuffled 95% +0.54) | Chrysos yr $  1,846
   45 min top  4%:   514 trades, win  52%, avg $  1.92, net $     987, Sharpe +0.14 (shuffled 95% +0.63) | Chrysos yr $  3,461
   45 min top  5%:   663 trades, win  53%, avg $ -0.51, net $    -336, Sharpe -0.04 (shuffled 95% +0.72) | Chrysos yr $  2,221
   45 min top  6%:   820 trades, win  52%, avg $  0.01, net $      11, Sharpe +0.00 (shuffled 95% +0.78) | Chrysos yr $  2,019
   45 min top  7%:   949 trades, win  51%, avg $  2.52, net $   2,390, Sharpe +0.26 (shuffled 95% +0.67) | Chrysos yr $  3,076
   45 min top  8%: 1,099 trades, win  51%, avg $  1.90, net $   2,085, Sharpe +0.21 (shuffled 95% +0.64) | Chrysos yr $  3,001
   45 min top 10%: 1,345 trades, win  52%, avg $  2.30, net $   3,089, Sharpe +0.27 (shuffled 95% +0.51) | Chrysos yr $  4,116

## 4 FAMILY - the best of the 24 books when the model's sides are dealt to the wrong trades (one deal for all books, 1,000 deals)
   95th percentile of that best Sharpe +0.96 (median +0.40) | the book +0.01 -> family-wise p 0.884 | stricter, a separate shuffle per book: +1.07

## 5-6 OTHER WAYS TO TRAIN THE SAME MODEL (30 min, top 5 %)
   re-trained monthly :   915 trades, win  53%, avg $  0.39, net $     359, Sharpe +0.06 (shuffled 95% +0.29) | Chrysos yr $   -770
   seed 1             : 1,035 trades, win  51%, avg $ -2.23, net $  -2,304, Sharpe -0.27 (shuffled 95% +0.39) | Chrysos yr $   -594
   seed 2             :   971 trades, win  50%, avg $  1.84, net $   1,788, Sharpe +0.23 (shuffled 95% +0.42) | Chrysos yr $  2,533
   seed 3             :   982 trades, win  52%, avg $  0.37, net $     361, Sharpe +0.05 (shuffled 95% +0.58) | Chrysos yr $  2,818
   seed 4             :   899 trades, win  50%, avg $  1.27, net $   1,146, Sharpe +0.17 (shuffled 95% +0.40) | Chrysos yr $    487
   average of 5 seeds :   872 trades, win  52%, avg $ -0.30, net $    -263, Sharpe -0.03 (shuffled 95% +0.53) | Chrysos yr $  1,396
   smaller trees (depth 2): 1,062 trades, win  50%, avg $ -1.05, net $  -1,113, Sharpe -0.15 (shuffled 95% +0.30) | Chrysos yr $    242 | AUC 0.519
   bigger trees (depth 5):   930 trades, win  52%, avg $  7.46, net $   6,937, Sharpe +0.96 (shuffled 95% +0.47) | Chrysos yr $  3,337 | AUC 0.517
   straight-line model   : 1,008 trades, win  50%, avg $ -1.52, net $  -1,535, Sharpe -0.14 (shuffled 95% +0.56) | Chrysos yr $  1,260 | AUC 0.514

## 7 FILLS AND COSTS - the book's trades, entered differently
   at the next minute's open: avg $  0.06, net $      53, Sharpe +0.01 | Chrysos yr $   -394
   one whole minute late    : avg $ -0.65, net $    -588, Sharpe -0.09 | Chrysos yr $ -1,201
   costs x 1.5              : avg $ -1.02, net $    -916, Sharpe -0.15 | Chrysos yr $   -698
   costs x 2                : avg $ -2.14, net $  -1,925, Sharpe -0.31 | Chrysos yr $   -987

## 8 SPREAD OF THE PROFIT
   the 10 best trades made $3,452; without them the book nets $-3,358
   best: 2026-03-31 12:15 $+528 | 2022-01-28 09:30 $+427 | 2025-04-04 14:00 $+418 | 2024-12-18 14:00 $+371 | 2025-04-04 10:15 $+300
   contract-roll weeks (day 5-22 of Mar/Jun/Sep/Dec): 170 trades, net $+1,557, avg $+9.16 | other weeks: 731 trades, net $-1,463, avg $-2.00
   biggest 1-minute jumps inside a hold: 2022-11-02 14:45 0.67% $-392 | 2022-07-27 14:15 0.55% $+286 | 2025-04-04 10:45 0.54% $-613

## 9 LONG / SHORT
   longs 370: net $+2,590, avg $+7.00 | shorts 531: net $-2,497, avg $-4.70
   the same entries always long $+2,708, always short $-6,745; the book $+93
   by time of day: 09:30-10:30 n 140 $-2,708 | 10:30-12:00 n 189 $-934 | 12:00-14:00 n 313 $+2,757 | 14:00-16:00 n 259 $+978

## WHAT THE MODEL KNOWS (30 min)
   without levels   : AUC +0.0039 lower | its top-5% book: net $  -1,081, Sharpe -0.17
   without vol      : AUC +0.0029 lower | its top-5% book: net $     882, Sharpe +0.10
   without calendar : AUC +0.0009 lower | its top-5% book: net $    -241, Sharpe -0.03
   without micro    : AUC +0.0001 lower | its top-5% book: net $  -1,007, Sharpe -0.14
   without flags    : AUC -0.0000 lower | its top-5% book: net $  -1,078, Sharpe -0.16
   without momentum : AUC -0.0015 lower | its top-5% book: net $  -1,038, Sharpe -0.13
   single features, AUC lost when shuffled out of sample: d_onh +0.0055, since18 +0.0042, d_poc +0.0036, d_pdc +0.0034, y2 +0.0030, d_round +0.0027, vol30 +0.0026, vol_reg +0.0022, d_pdh +0.0019, pos_day +0.0013
   the rule in words - a small tree that imitates WHEN the book goes long (class 1) or short (class 0); r = move so far / yesterday's range:
      |--- d_onh <= 0.14
      |   |--- vol_reg <= 1.00
      |   |   |--- yday <= -0.58
      |   |   |   |--- class: 0
      |   |   |--- yday >  -0.58
      |   |   |   |--- class: 0
      |   |--- vol_reg >  1.00
      |   |   |--- volu <= 4.20
      |   |   |   |--- class: 0
      |   |   |--- volu >  4.20
      |   |   |   |--- class: 1
      |--- d_onh >  0.14
      |   |--- d_onl <= 1.95
      |   |   |--- y2 <= -0.60
      |   |   |   |--- class: 1
      |   |   |--- y2 >  -0.60
      |   |   |   |--- class: 1
      |   |--- d_onl >  1.95
      |   |   |--- class: 1
      leaves: n 42 long 33% avg $+15.50 | n 412 long 4% avg $-4.46 | n 69 long 10% avg $-7.17 | n 85 long 66% avg $-24.24 | n 41 long 90% avg $+17.76 | n 212 long 100% avg $+15.38 | n 40 long 70% avg $-3.79

## 11 TICKS - 258 trades since 2025-12-15 re-run on the MNQ ticks (258 found)
   1-minute bars: net $-409, avg $-1.59, win 50% | ticks: net $-397, avg $-1.54, win 51% | same sign 100% of trades, correlation +1.00
   daily Sharpe on ticks -0.24 (241 days)

## 12 SISTER MARKET - the same recipe trained on ES (MES: costs 0.75 pts a trade)
   AUC 0.505 (z +1.4) | top 5%: 1,012 trades, win  44%, avg $ -3.87, net $  -3,914, Sharpe -0.99 (shuffled 95% -0.77) | Chrysos yr $   -174 | gross -0.03 pts a trade

## VERDICT - the twelve checks
    1 SIDES      FAIL  Sharpe +0.01 vs shuffled-sides 95% +0.33 (p 0.171)
    2 DOSE       FAIL  top 5%: +2.67 pts (day-t +0.7) vs least confident half +0.21
    3 NEIGHBOURS FAIL  15/24 books make money; the four next to it: $+1,744, $-655, $-398, $-336
    4 FAMILY     FAIL  Sharpe +0.01 vs best-of-24 bar +0.96 (family-wise p 0.884)
    5 MONTHLY    FAIL  net $+359, Sharpe +0.06 vs its shuffled 95% +0.29
    6 SEEDS      FAIL  nets $+93, $-2,304, $+1,788, $+361, $+1,146; median Sharpe +0.05
    7 FILLS      FAIL  next open $+53, 1 min late $-588, costs x2 $-1,925
    8 SPREAD     FAIL  without the 10 best $-3,358; roll weeks carry $+1,557 of $+93
    9 NOT BETA   FAIL  book $+93 vs always long $+2,708 / always short $-6,745
   10 YEARS      FAIL  2/5 years > 0, 2022-25 together $+182
   11 TICKS      FAIL  ticks $-397 vs 1-minute $-409 on the same 258 trades
   12 SISTER     FAIL  ES AUC z +1.4, top-5% gross -0.03 pts a trade, net $-3,914
   0 of 12 pass -> NOT PROVEN - DEAD: it does not beat chance, or does not survive real fills   (failed: SIDES, YEARS, DOSE, NEIGHBOURS, FAMILY, MONTHLY, SEEDS, FILLS, SPREAD, NOT BETA, TICKS, SISTER)

## LUCIDFLEX 50K on the Chrysos year (242 days from 2025-12-12; per micro: $-409 net, a day $-1.7 +- 107)
   the Chrysos way, 1-minute bars (evaluation at N micros, funded at N/2, 1,000 reshuffles):
      2 micros: pass   7% in  76 d | funded lost  45% | 5 payouts   0% | paid avg $   164
      4 micros: pass  13% in  43 d | funded lost  99% | 5 payouts   0% | paid avg $   463
      6 micros: pass  14% in  28 d | funded lost 100% | 5 payouts   0% | paid avg $   611
      8 micros: pass  12% in  23 d | funded lost 100% | 5 payouts   0% | paid avg $   688
     10 micros: pass  11% in  21 d | funded lost 100% | 5 payouts   0% | paid avg $   747
   the Chrysos way, ticks (evaluation at N micros, funded at N/2, 1,000 reshuffles):
      2 micros: pass   7% in  76 d | funded lost  43% | 5 payouts   0% | paid avg $   164
      4 micros: pass  12% in  41 d | funded lost  99% | 5 payouts   0% | paid avg $   470
      6 micros: pass  13% in  26 d | funded lost 100% | 5 payouts   0% | paid avg $   588
      8 micros: pass  11% in  21 d | funded lost 100% | 5 payouts   0% | paid avg $   628
     10 micros: pass   9% in  18 d | funded lost 100% | 5 payouts   0% | paid avg $   688
   THE JOURNEY (ticks): buy an evaluation ($127), re-buy on a fail, trade the funded account, 120 trading days. Money out within 40 / 60 / 90 days, and what is left after fees.
     eval/funded micros | reshuffled days: out by 40d  60d  90d | net at 120d (share > 0) | REAL order, every start day: out by 60d  90d | net
      2 /  1             |          0%   0%   0% | $   -220 (  0%)       |                    0%   0% | $   -218
      2 /  2             |          0%   0%   0% | $   -222 (  0%)       |                    0%   0% | $   -218
      4 /  2             |          0%   1%   2% | $   -395 (  4%)       |                    0%   0% | $   -424
      4 /  4             |          1%   2%   4% | $   -372 (  7%)       |                    0%   0% | $   -424
      6 /  3             |          1%   2%   8% | $   -481 ( 11%)       |                    0%   0% | $   -618
      6 /  6             |          1%   4%   9% | $   -442 ( 12%)       |                    0%   0% | $   -649
      8 /  4             |          1%   4%   9% | $   -658 ( 12%)       |                    0%   0% | $   -784
      8 /  8             |          1%   5%   9% | $   -657 ( 11%)       |                    0%   6% | $   -671
     10 /  5             |          1%   5%  10% | $   -764 ( 11%)       |                    0%   0% | $   -973
     10 / 10             |          2%   4%   8% | $   -785 ( 11%)       |                    0%  16% | $   -796
     15 /  7             |          2%   6%  11% | $ -1,117 ( 10%)       |                    0%   0% | $ -1,236
     15 / 15             |          2%   4%   8% | $ -1,142 ( 10%)       |                    0%  16% | $   -971
     20 / 10             |          2%   4%   8% | $ -1,295 ( 10%)       |                    0%  16% | $ -1,082
     20 / 20             |          2%   4%   8% | $ -1,304 ( 10%)       |                    0%   0% | $ -1,394
     for scale - the same days with the average taken out (no edge), 6 / 6: out by 60d 6%, 90d 10%, net $-361 (15% > 0)
   every calendar year in its REAL order (1-minute bars, 6 / 6 micros, every start day with 120 days after it):
     2022: per micro $-946 | out by 60d   0%, 90d  14% | net at 120d $    127 (39% of starts > 0)
     2023: per micro $+662 | out by 60d   0%, 90d   0% | net at 120d $   -277 (0% of starts > 0)
     2024: per micro $+1,692 | out by 60d  22%, 90d  68% | net at 120d $  1,517 (95% of starts > 0)
     2025: per micro $-1,226 | out by 60d   0%, 90d   0% | net at 120d $   -383 (0% of starts > 0)
     2026: per micro $-89 | out by 60d   0%, 90d   0% | net at 120d $   -620 (0% of starts > 0)
