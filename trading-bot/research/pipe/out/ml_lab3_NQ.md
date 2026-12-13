ML LAB 3 NQ | 53,727 decision points kept of 55,536 (2017-12-05 -> 2026-11-27) | 34 features
dropped: 777 dead-market points (half days), 43 contract-roll sessions (last: 2025-09-18, 2025-12-17, 2026-03-18, 2026-06-17, 2026-06-22, 2026-09-16)

## THE BOOK: 30 min, top 5 %, quarterly, seed 0   (ml_lab2 before the clean-up: 863 trades, +$6,021, Sharpe +0.94)
   model out of sample: AUC 0.520 (z +6.0)
     906 trades, win  55%, avg $  2.37, net $   2,150, Sharpe +0.30 (shuffled 95% +0.63) | Chrysos yr $  3,093 | coin-flip sides 95% +0.49
   by year: 2022 $-2,291 2023 $+983 2024 $+826 2025 $-406 2026 $+3,038 | Chrysos year Sharpe +1.72
   gross edge by year (is it always there, or only now?): 2022: 127 trades, -7.90 pts = -5.79 bp (costs 0.88 bp) | 2023: 193 trades, +3.67 pts = +2.90 bp (costs 0.81 bp) | 2024: 227 trades, +2.94 pts = +1.47 bp (costs 0.58 bp) | 2025: 171 trades, -0.07 pts = -0.46 bp (costs 0.49 bp) | 2026: 188 trades, +9.20 pts = +3.33 bp (costs 0.41 bp)
   longs 94% of trades
   by quarter (11/20 green): 2022Q1 -1,205 2022Q2 -264 2022Q3 -1,003 2022Q4 +182 2023Q1 +494 2023Q2 +249 2023Q3 -344 2023Q4 +584 2024Q1 -86 2024Q2 +690 2024Q3 -153 2024Q4 +375 2025Q1 -268 2025Q2 -615 2025Q3 -210 2025Q4 +687 2026Q1 +675 2026Q2 +1,919 2026Q3 +437 2026Q4 +7

## 2 DOSE - gross points the model's way by confidence (all out-of-sample decision points; costs are 1.12 points a trade)
   least confident 50%  n 14,638  gross  -0.40 pts (day-t  +2.5)  after costs $  -3.04 a trade
   50-75%               n  7,317  gross  +1.41 pts (day-t  +1.9)  after costs $  +0.58 a trade
   75-90%               n  4,394  gross  +1.27 pts (day-t  -0.9)  after costs $  +0.30 a trade
   90-95%               n  1,464  gross  +0.61 pts (day-t  -0.6)  after costs $  -1.02 a trade
   95-98%               n    878  gross  +2.75 pts (day-t  +0.4)  after costs $  +3.25 a trade
   top 2%               n    586  gross  +1.53 pts (day-t  -1.0)  after costs $  +0.82 a trade

## 3 NEIGHBOURS - every top % x horizon (seed 0, quarterly)
   20 min top  2%:   391 trades, win  53%, avg $  6.44, net $   2,519, Sharpe +0.90 (shuffled 95% +1.16) | Chrysos yr $  1,179
   20 min top  3%:   572 trades, win  52%, avg $  3.79, net $   2,171, Sharpe +0.63 (shuffled 95% +0.99) | Chrysos yr $  1,397
   20 min top  4%:   755 trades, win  53%, avg $  3.67, net $   2,768, Sharpe +0.66 (shuffled 95% +1.04) | Chrysos yr $  2,161
   20 min top  5%:   961 trades, win  54%, avg $  3.21, net $   3,087, Sharpe +0.66 (shuffled 95% +1.02) | Chrysos yr $  2,267
   20 min top  6%: 1,130 trades, win  54%, avg $  3.28, net $   3,709, Sharpe +0.77 (shuffled 95% +1.12) | Chrysos yr $  2,576
   20 min top  7%: 1,292 trades, win  53%, avg $  2.82, net $   3,639, Sharpe +0.65 (shuffled 95% +0.98) | Chrysos yr $  2,688
   20 min top  8%: 1,469 trades, win  53%, avg $  1.28, net $   1,878, Sharpe +0.32 (shuffled 95% +0.61) | Chrysos yr $  2,774
   20 min top 10%: 1,821 trades, win  53%, avg $  0.62, net $   1,126, Sharpe +0.18 (shuffled 95% +0.30) | Chrysos yr $  1,899
   30 min top  2%:   367 trades, win  56%, avg $  1.87, net $     687, Sharpe +0.18 (shuffled 95% +0.25) | Chrysos yr $  1,740
   30 min top  3%:   573 trades, win  56%, avg $  4.43, net $   2,536, Sharpe +0.47 (shuffled 95% +0.65) | Chrysos yr $  2,040
   30 min top  4%:   747 trades, win  55%, avg $  1.03, net $     771, Sharpe +0.12 (shuffled 95% +0.40) | Chrysos yr $  2,258
   30 min top  5%:   906 trades, win  55%, avg $  2.37, net $   2,150, Sharpe +0.30 (shuffled 95% +0.63) | Chrysos yr $  3,093   <- THE BOOK
   30 min top  6%: 1,085 trades, win  54%, avg $  3.66, net $   3,968, Sharpe +0.47 (shuffled 95% +0.55) | Chrysos yr $  4,649
   30 min top  7%: 1,279 trades, win  53%, avg $  3.30, net $   4,219, Sharpe +0.42 (shuffled 95% +0.68) | Chrysos yr $  3,941
   30 min top  8%: 1,466 trades, win  53%, avg $  2.85, net $   4,183, Sharpe +0.42 (shuffled 95% +0.67) | Chrysos yr $  4,008
   30 min top 10%: 1,844 trades, win  52%, avg $  2.35, net $   4,330, Sharpe +0.38 (shuffled 95% +0.85) | Chrysos yr $  4,010
   45 min top  2%:   258 trades, win  58%, avg $  5.46, net $   1,409, Sharpe +0.36 (shuffled 95% +0.84) | Chrysos yr $  1,549
   45 min top  3%:   359 trades, win  57%, avg $  3.65, net $   1,312, Sharpe +0.27 (shuffled 95% +0.85) | Chrysos yr $  1,336
   45 min top  4%:   493 trades, win  57%, avg $  8.94, net $   4,406, Sharpe +0.74 (shuffled 95% +1.03) | Chrysos yr $  2,620
   45 min top  5%:   618 trades, win  56%, avg $  3.75, net $   2,319, Sharpe +0.34 (shuffled 95% +0.55) | Chrysos yr $  2,868
   45 min top  6%:   746 trades, win  54%, avg $  3.47, net $   2,588, Sharpe +0.35 (shuffled 95% +0.69) | Chrysos yr $  2,142
   45 min top  7%:   872 trades, win  53%, avg $  2.92, net $   2,544, Sharpe +0.33 (shuffled 95% +0.71) | Chrysos yr $  2,083
   45 min top  8%:   994 trades, win  53%, avg $  0.23, net $     226, Sharpe +0.03 (shuffled 95% +0.34) | Chrysos yr $  2,862
   45 min top 10%: 1,287 trades, win  51%, avg $ -3.07, net $  -3,945, Sharpe -0.39 (shuffled 95% +0.18) | Chrysos yr $  1,066

## 4 FAMILY - the best of the 24 books when the model's sides are dealt to the wrong trades (one deal for all books, 1,000 deals)
   95th percentile of that best Sharpe +1.23 (median +0.94) | the book +0.30 -> family-wise p 1.000 | stricter, a separate shuffle per book: +1.18

## 5-6 OTHER WAYS TO TRAIN THE SAME MODEL (30 min, top 5 %)
   re-trained monthly :   884 trades, win  54%, avg $ -0.60, net $    -535, Sharpe -0.08 (shuffled 95% +0.28) | Chrysos yr $     76
   seed 1             :   852 trades, win  55%, avg $  6.65, net $   5,667, Sharpe +0.79 (shuffled 95% +0.84) | Chrysos yr $  3,174
   seed 2             :   818 trades, win  52%, avg $  0.56, net $     459, Sharpe +0.07 (shuffled 95% +0.40) | Chrysos yr $    650
   seed 3             :   895 trades, win  53%, avg $ -0.85, net $    -763, Sharpe -0.09 (shuffled 95% +0.32) | Chrysos yr $  2,275
   seed 4             :   812 trades, win  53%, avg $  0.43, net $     345, Sharpe +0.04 (shuffled 95% +0.37) | Chrysos yr $  2,805
   average of 5 seeds :   810 trades, win  54%, avg $ -0.28, net $    -228, Sharpe -0.03 (shuffled 95% +0.25) | Chrysos yr $  2,206
   smaller trees (depth 2):   964 trades, win  54%, avg $  0.62, net $     596, Sharpe +0.07 (shuffled 95% +0.25) | Chrysos yr $  1,644 | AUC 0.521
   bigger trees (depth 5):   888 trades, win  55%, avg $  5.31, net $   4,718, Sharpe +0.61 (shuffled 95% +1.01) | Chrysos yr $  4,547 | AUC 0.518
   straight-line model   :   880 trades, win  55%, avg $ -2.90, net $  -2,551, Sharpe -0.34 (shuffled 95% +0.20) | Chrysos yr $    303 | AUC 0.516

## 7 FILLS AND COSTS - the book's trades, entered differently
   at the next minute's open: avg $  2.27, net $   2,060, Sharpe +0.28 | Chrysos yr $  3,083
   one whole minute late    : avg $  0.75, net $     682, Sharpe +0.10 | Chrysos yr $  1,950
   costs x 1.5              : avg $  1.25, net $   1,135, Sharpe +0.16 | Chrysos yr $  2,877
   costs x 2                : avg $  0.13, net $     121, Sharpe +0.02 | Chrysos yr $  2,660

## 8 SPREAD OF THE PROFIT
   the 10 best trades made $4,045; without them the book nets $-1,895
   best: 2025-04-09 15:00 $+918 | 2026-03-31 12:15 $+528 | 2025-11-17 09:30 $+458 | 2026-11-25 10:00 $+409 | 2022-04-28 12:15 $+308
   contract-roll weeks (day 5-22 of Mar/Jun/Sep/Dec): 166 trades, net $+557, avg $+3.35 | other weeks: 740 trades, net $+1,593, avg $+2.15
   biggest 1-minute jumps inside a hold: 2025-04-09 14:15 0.63% $-32 | 2022-09-21 14:45 0.62% $-185 | 2022-10-14 09:45 0.61% $-280

## 9 LONG / SHORT
   longs 848: net $+2,530, avg $+2.98 | shorts 58: net $-380, avg $-6.56
   the same entries always long $+2,651, always short $-6,710; the book $+2,150
   by time of day: 09:30-10:30 n 146 $+783 | 10:30-12:00 n 204 $-500 | 12:00-14:00 n 285 $+2,435 | 14:00-16:00 n 271 $-568

## WHAT THE MODEL KNOWS (30 min)
   without micro    : AUC +0.0035 lower | its top-5% book: net $     497, Sharpe +0.06
   without flags    : AUC +0.0030 lower | its top-5% book: net $   1,114, Sharpe +0.15
   without calendar : AUC +0.0027 lower | its top-5% book: net $   4,422, Sharpe +0.52
   without vol      : AUC +0.0015 lower | its top-5% book: net $      74, Sharpe +0.01
   without levels   : AUC +0.0009 lower | its top-5% book: net $   3,027, Sharpe +0.44
   without momentum : AUC -0.0036 lower | its top-5% book: net $   1,049, Sharpe +0.14
   single features, AUC lost when shuffled out of sample: d_onh +0.0058, since18 +0.0038, r60 +0.0034, d_pdc +0.0034, since930 +0.0030, d_round +0.0027, d_pdh +0.0026, gap +0.0021, wd +0.0014, r15 +0.0011
   the rule in words - a small tree that imitates WHEN the book goes long (class 1) or short (class 0); r = move so far / yesterday's range:
      |--- d_val <= -0.26
      |   |--- class: 0
      |--- d_val >  -0.26
      |   |--- gap <= -0.47
      |   |   |--- class: 1
      |   |--- gap >  -0.47
      |   |   |--- d_onh <= -0.63
      |   |   |   |--- class: 1
      |   |   |--- d_onh >  -0.63
      |   |   |   |--- class: 1
      leaves: n 67 long 40% avg $+1.51 | n 41 long 80% avg $+16.42 | n 55 long 87% avg $+7.04 | n 743 long 100% avg $+1.33

## 11 TICKS - 193 trades since 2025-12-15 re-run on the MNQ ticks (193 found)
   1-minute bars: net $+3,093, avg $+16.02, win 59% | ticks: net $+3,092, avg $+16.02, win 59% | same sign 99% of trades, correlation +1.00
   daily Sharpe on ticks +1.72 (241 days)

## 12 SISTER MARKET - the same recipe trained on ES (MES: costs 0.75 pts a trade)
   AUC 0.513 (z +3.8) | top 5%: 1,040 trades, win  52%, avg $ -2.58, net $  -2,680, Sharpe -0.71 (shuffled 95% -0.15) | Chrysos yr $   -409 | gross +0.23 pts a trade

## VERDICT - the twelve checks
    1 SIDES      FAIL  Sharpe +0.30 vs shuffled-sides 95% +0.63 (p 0.473)
    2 DOSE       FAIL  top 5%: +2.26 pts (day-t -0.4) vs least confident half -0.40
    3 NEIGHBOURS PASS  23/24 books make money; the four next to it: $+771, $+3,968, $+3,087, $+2,319
    4 FAMILY     FAIL  Sharpe +0.30 vs best-of-24 bar +1.23 (family-wise p 1.000)
    5 MONTHLY    FAIL  net $-535, Sharpe -0.08 vs its shuffled 95% +0.28
    6 SEEDS      FAIL  nets $+2,150, $+5,667, $+459, $-763, $+345; median Sharpe +0.07
    7 FILLS      PASS  next open $+2,060, 1 min late $+682, costs x2 $+121
    8 SPREAD     FAIL  without the 10 best $-1,895; roll weeks carry $+557 of $+2,150
    9 NOT BETA   FAIL  book $+2,150 vs always long $+2,651 / always short $-6,710
   10 YEARS      FAIL  3/5 years > 0, 2022-25 together $-888
   11 TICKS      PASS  ticks $+3,092 vs 1-minute $+3,093 on the same 193 trades
   12 SISTER     PASS  ES AUC z +3.8, top-5% gross +0.23 pts a trade, net $-2,680
   4 of 12 pass -> NOT PROVEN - DEAD: it does not beat chance, or does not survive real fills   (failed: SIDES, YEARS, DOSE, FAMILY, MONTHLY, SEEDS, SPREAD, NOT BETA)

## LUCIDFLEX 50K on the Chrysos year (242 days from 2025-12-12; per micro: $3,093 net, a day $+12.8 +- 118)
   the Chrysos way, 1-minute bars (evaluation at N micros, funded at N/2, 1,000 reshuffles):
      2 micros: pass  82% in 109 d | funded lost   8% | 5 payouts   0% | paid avg $ 1,805
      4 micros: pass  42% in  57 d | funded lost  58% | 5 payouts  16% | paid avg $ 3,001
      6 micros: pass  31% in  39 d | funded lost  68% | 5 payouts  30% | paid avg $ 3,407
      8 micros: pass  23% in  34 d | funded lost  71% | 5 payouts  29% | paid avg $ 3,373
     10 micros: pass  20% in  31 d | funded lost  70% | 5 payouts  30% | paid avg $ 3,371
   the Chrysos way, ticks (evaluation at N micros, funded at N/2, 1,000 reshuffles):
      2 micros: pass  84% in 108 d | funded lost  10% | 5 payouts   0% | paid avg $ 1,813
      4 micros: pass  45% in  56 d | funded lost  58% | 5 payouts   0% | paid avg $ 2,918
      6 micros: pass  33% in  40 d | funded lost  70% | 5 payouts  29% | paid avg $ 3,404
      8 micros: pass  25% in  32 d | funded lost  69% | 5 payouts  31% | paid avg $ 3,532
     10 micros: pass  23% in  31 d | funded lost  70% | 5 payouts  30% | paid avg $ 3,467
   THE JOURNEY (ticks): buy an evaluation ($127), re-buy on a fail, trade the funded account, 120 trading days. Money out within 40 / 60 / 90 days, and what is left after fees.
     eval/funded micros | reshuffled days: out by 40d  60d  90d | net at 120d (share > 0) | REAL order, every start day: out by 60d  90d | net
      2 /  1             |          0%   0%   1% | $   -110 (  6%)       |                    0%   0% | $   -101
      2 /  2             |          0%   0%   5% | $    -24 ( 14%)       |                    0%   9% | $     60
      4 /  2             |          0%   2%  11% | $     26 ( 26%)       |                    6%  50% | $    400
      4 /  4             |          0%   4%  16% | $    230 ( 29%)       |                   24%  68% | $  1,061
      6 /  3             |          1%   5%  19% | $    191 ( 35%)       |                   18%  39% | $    638
      6 /  6             |          1%   6%  19% | $    333 ( 31%)       |                   24%  46% | $  1,395
      8 /  4             |          1%   6%  22% | $    236 ( 35%)       |                   27%  70% | $  1,143
      8 /  8             |          1%   6%  18% | $    220 ( 27%)       |                   24%  54% | $  1,830
     10 /  5             |          1%   7%  21% | $    189 ( 31%)       |                   24%  54% | $  1,281
     10 / 10             |          2%   6%  18% | $    198 ( 27%)       |                   24%  54% | $  1,783
     15 /  7             |          1%   7%  19% | $      9 ( 26%)       |                   30%  54% | $  1,631
     15 / 15             |          2%   6%  16% | $    -17 ( 24%)       |                    0%   0% | $   -805
     20 / 10             |          2%   6%  17% | $   -132 ( 25%)       |                   30%  54% | $  1,575
     20 / 20             |          2%   5%  15% | $   -249 ( 21%)       |                    0%   0% | $   -922
     for scale - the same days with the average taken out (no edge), 6 / 6: out by 60d 1%, 90d 3%, net $-603 (4% > 0)
   every calendar year in its REAL order (1-minute bars, 6 / 6 micros, every start day with 120 days after it):
     2022: per micro $-2,291 | out by 60d   0%, 90d   0% | net at 120d $   -672 (0% of starts > 0)
     2023: per micro $+983 | out by 60d   1%, 90d   9% | net at 120d $   -317 (18% of starts > 0)
     2024: per micro $+826 | out by 60d   0%, 90d   0% | net at 120d $   -250 (0% of starts > 0)
     2025: per micro $-406 | out by 60d   0%, 90d   0% | net at 120d $   -407 (0% of starts > 0)
     2026: per micro $+3,038 | out by 60d  26%, 90d  50% | net at 120d $  1,591 (77% of starts > 0)
