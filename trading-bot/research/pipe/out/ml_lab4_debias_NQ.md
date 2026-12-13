ML LAB4 DEBIAS NQ | label: beats the usual drift | 53,727 decision points kept of 55,536 (2017-12-05 -> 2026-11-27) | 34 features
dropped: 777 dead-market points (half days), 43 contract-roll sessions (last: 2025-09-18, 2025-12-17, 2026-03-18, 2026-06-17, 2026-06-22, 2026-09-16)

## THE BOOK: 30 min, top 5 %, quarterly, seed 0
   model out of sample: AUC 0.520 (z +5.9)
     978 trades, win  55%, avg $  6.40, net $   6,260, Sharpe +0.84 (shuffled 95% +0.84) | Chrysos yr $  2,041 | coin-flip sides 95% +0.45
   by year: 2022 $-485 2023 $+758 2024 $+2,729 2025 $+1,076 2026 $+2,183 | Chrysos year Sharpe +1.25
   gross edge by year (is it always there, or only now?): 2022: 179 trades, -0.23 pts = -0.22 bp (costs 0.88 bp) | 2023: 195 trades, +3.06 pts = +2.23 bp (costs 0.81 bp) | 2024: 220 trades, +7.32 pts = +3.74 bp (costs 0.58 bp) | 2025: 220 trades, +3.56 pts = +1.42 bp (costs 0.48 bp) | 2026: 164 trades, +7.78 pts = +2.80 bp (costs 0.41 bp)
   longs 96% of trades
   by quarter (12/20 green): 2022Q1 +503 2022Q2 -1,343 2022Q3 +401 2022Q4 -46 2023Q1 -547 2023Q2 +1,084 2023Q3 +288 2023Q4 -68 2024Q1 -369 2024Q2 +1,343 2024Q3 +980 2024Q4 +776 2025Q1 -46 2025Q2 -36 2025Q3 +598 2025Q4 +560 2026Q1 -231 2026Q2 +1,507 2026Q3 +638 2026Q4 +269

## 2 DOSE - gross points the model's way by confidence (all out-of-sample decision points; costs are 1.12 points a trade)
   least confident 50%  n 14,638  gross  -0.27 pts (day-t  +2.5)  after costs $  -2.79 a trade
   50-75%               n  7,319  gross  +0.75 pts (day-t  +0.9)  after costs $  -0.75 a trade
   75-90%               n  4,392  gross  +0.58 pts (day-t  +0.0)  after costs $  -1.07 a trade
   90-95%               n  1,464  gross  +1.81 pts (day-t  +0.6)  after costs $  +1.37 a trade
   95-98%               n    878  gross  +2.32 pts (day-t  +0.5)  after costs $  +2.39 a trade
   top 2%               n    586  gross  +5.60 pts (day-t  +2.3)  after costs $  +8.96 a trade

## 3 NEIGHBOURS - every top % x horizon (seed 0, quarterly)
   20 min top  2%:   427 trades, win  52%, avg $  5.14, net $   2,193, Sharpe +0.62 (shuffled 95% +0.62) | Chrysos yr $  2,943
   20 min top  3%:   612 trades, win  53%, avg $  5.31, net $   3,250, Sharpe +0.87 (shuffled 95% +0.87) | Chrysos yr $  3,058
   20 min top  4%:   803 trades, win  53%, avg $  4.34, net $   3,485, Sharpe +0.84 (shuffled 95% +0.90) | Chrysos yr $  3,042
   20 min top  5%:   992 trades, win  54%, avg $  3.41, net $   3,381, Sharpe +0.70 (shuffled 95% +0.71) | Chrysos yr $  3,064
   20 min top  6%: 1,167 trades, win  54%, avg $  2.59, net $   3,019, Sharpe +0.55 (shuffled 95% +0.57) | Chrysos yr $  2,810
   20 min top  7%: 1,354 trades, win  53%, avg $  0.97, net $   1,313, Sharpe +0.23 (shuffled 95% +0.30) | Chrysos yr $  1,733
   20 min top  8%: 1,529 trades, win  53%, avg $  0.26, net $     403, Sharpe +0.07 (shuffled 95% +0.18) | Chrysos yr $  2,034
   20 min top 10%: 1,889 trades, win  54%, avg $  1.79, net $   3,375, Sharpe +0.45 (shuffled 95% +0.51) | Chrysos yr $  2,068
   30 min top  2%:   418 trades, win  57%, avg $  8.53, net $   3,567, Sharpe +0.81 (shuffled 95% +1.14) | Chrysos yr $  1,934
   30 min top  3%:   614 trades, win  57%, avg $  7.39, net $   4,540, Sharpe +0.86 (shuffled 95% +1.03) | Chrysos yr $  2,331
   30 min top  4%:   790 trades, win  56%, avg $  6.39, net $   5,050, Sharpe +0.78 (shuffled 95% +0.82) | Chrysos yr $  2,224
   30 min top  5%:   978 trades, win  55%, avg $  6.40, net $   6,260, Sharpe +0.84 (shuffled 95% +0.84) | Chrysos yr $  2,041   <- THE BOOK
   30 min top  6%: 1,152 trades, win  54%, avg $  4.31, net $   4,969, Sharpe +0.59 (shuffled 95% +0.71) | Chrysos yr $  1,565
   30 min top  7%: 1,339 trades, win  54%, avg $  6.61, net $   8,848, Sharpe +0.87 (shuffled 95% +0.99) | Chrysos yr $  3,611
   30 min top  8%: 1,500 trades, win  55%, avg $  6.36, net $   9,538, Sharpe +0.93 (shuffled 95% +1.03) | Chrysos yr $  4,067
   30 min top 10%: 1,839 trades, win  54%, avg $  4.80, net $   8,828, Sharpe +0.79 (shuffled 95% +0.82) | Chrysos yr $  4,437
   45 min top  2%:   281 trades, win  56%, avg $  9.51, net $   2,672, Sharpe +0.63 (shuffled 95% +1.14) | Chrysos yr $  1,357
   45 min top  3%:   411 trades, win  53%, avg $  2.14, net $     880, Sharpe +0.17 (shuffled 95% +0.66) | Chrysos yr $  1,282
   45 min top  4%:   528 trades, win  54%, avg $  1.34, net $     710, Sharpe +0.11 (shuffled 95% +0.64) | Chrysos yr $  2,863
   45 min top  5%:   637 trades, win  53%, avg $  2.67, net $   1,702, Sharpe +0.24 (shuffled 95% +0.52) | Chrysos yr $  3,461
   45 min top  6%:   749 trades, win  53%, avg $  1.70, net $   1,273, Sharpe +0.17 (shuffled 95% +0.55) | Chrysos yr $  3,154
   45 min top  7%:   862 trades, win  53%, avg $ -1.04, net $    -894, Sharpe -0.11 (shuffled 95% +0.58) | Chrysos yr $  1,585
   45 min top  8%:   975 trades, win  53%, avg $ -2.06, net $  -2,013, Sharpe -0.22 (shuffled 95% +0.36) | Chrysos yr $    574
   45 min top 10%: 1,216 trades, win  53%, avg $ -1.58, net $  -1,919, Sharpe -0.18 (shuffled 95% +0.38) | Chrysos yr $ -1,121

## 4 FAMILY - the best of the 24 books when the model's sides are dealt to the wrong trades (one deal for all books, 1,000 deals)
   95th percentile of that best Sharpe +1.24 (median +0.96) | the book +0.84 -> family-wise p 0.799 | stricter, a separate shuffle per book: +1.22

## 5-6 OTHER WAYS TO TRAIN THE SAME MODEL (30 min, top 5 %)
   re-trained monthly :   905 trades, win  55%, avg $  6.92, net $   6,266, Sharpe +0.82 (shuffled 95% +0.87) | Chrysos yr $  2,327
   seed 1             :   908 trades, win  56%, avg $  8.76, net $   7,957, Sharpe +1.08 (shuffled 95% +1.21) | Chrysos yr $    742
   seed 2             :   855 trades, win  53%, avg $  3.38, net $   2,888, Sharpe +0.44 (shuffled 95% +0.77) | Chrysos yr $     68
   seed 3             :   850 trades, win  56%, avg $  7.62, net $   6,475, Sharpe +0.79 (shuffled 95% +0.88) | Chrysos yr $  1,552
   seed 4             :   890 trades, win  54%, avg $  3.61, net $   3,210, Sharpe +0.39 (shuffled 95% +0.64) | Chrysos yr $  1,289
   average of 5 seeds :   862 trades, win  56%, avg $  8.39, net $   7,230, Sharpe +0.85 (shuffled 95% +1.07) | Chrysos yr $  2,342
   smaller trees (depth 2): 1,041 trades, win  55%, avg $  3.81, net $   3,969, Sharpe +0.51 (shuffled 95% +0.56) | Chrysos yr $  3,999 | AUC 0.524
   bigger trees (depth 5):   908 trades, win  56%, avg $  9.74, net $   8,848, Sharpe +1.05 (shuffled 95% +0.69) | Chrysos yr $  4,833 | AUC 0.521
   straight-line model   :   914 trades, win  53%, avg $ -3.01, net $  -2,753, Sharpe -0.38 (shuffled 95% +0.07) | Chrysos yr $   -211 | AUC 0.516

## 7 FILLS AND COSTS - the book's trades, entered differently
   at the next minute's open: avg $  6.31, net $   6,168, Sharpe +0.83 | Chrysos yr $  2,041
   one whole minute late    : avg $  4.69, net $   4,583, Sharpe +0.68 | Chrysos yr $  1,123
   costs x 1.5              : avg $  5.28, net $   5,165, Sharpe +0.70 | Chrysos yr $  1,845
   costs x 2                : avg $  4.16, net $   4,070, Sharpe +0.55 | Chrysos yr $  1,649

## 8 SPREAD OF THE PROFIT
   the 10 best trades made $4,299; without them the book nets $+1,962
   best: 2025-04-09 13:30 $+942 | 2026-04-02 10:15 $+475 | 2025-11-17 09:30 $+458 | 2026-06-30 09:30 $+456 | 2024-12-18 14:00 $+371
   contract-roll weeks (day 5-22 of Mar/Jun/Sep/Dec): 172 trades, net $+301, avg $+1.75 | other weeks: 806 trades, net $+5,959, avg $+7.39
   biggest 1-minute jumps inside a hold: 2025-04-09 13:30 0.90% $+942 | 2025-04-09 14:15 0.63% $-32 | 2022-10-14 09:45 0.61% $-280

## 9 LONG / SHORT
   longs 936: net $+5,513, avg $+5.89 | shorts 42: net $+747, avg $+17.80
   the same entries always long $+4,577, always short $-8,959; the book $+6,260
   by time of day: 09:30-10:30 n 225 $+606 | 10:30-12:00 n 235 $+1,810 | 12:00-14:00 n 306 $+2,762 | 14:00-16:00 n 212 $+1,082

## WHAT THE MODEL KNOWS (30 min)
   without micro    : AUC +0.0031 lower | its top-5% book: net $   5,241, Sharpe +0.71
   without vol      : AUC +0.0019 lower | its top-5% book: net $   3,604, Sharpe +0.49
   without momentum : AUC +0.0000 lower | its top-5% book: net $   2,168, Sharpe +0.29
   without flags    : AUC -0.0002 lower | its top-5% book: net $   6,488, Sharpe +0.83
   without levels   : AUC -0.0003 lower | its top-5% book: net $  -2,102, Sharpe -0.29
   without calendar : AUC -0.0011 lower | its top-5% book: net $   6,281, Sharpe +0.72
   single features, AUC lost when shuffled out of sample: d_onh +0.0060, d_pdc +0.0049, d_pdh +0.0047, r60 +0.0035, since930 +0.0026, since18 +0.0020, day_rng +0.0018, d_val +0.0017, y2 +0.0014, r5 +0.0013
   the rule in words - a small tree that imitates WHEN the book goes long (class 1) or short (class 0); r = move so far / yesterday's range:
      |--- d_val <= -0.67
      |   |--- class: 0
      |--- d_val >  -0.67
      |   |--- since930 <= -0.59
      |   |   |--- class: 1
      |   |--- since930 >  -0.59
      |   |   |--- r15 <= -0.22
      |   |   |   |--- class: 1
      |   |   |--- r15 >  -0.22
      |   |   |   |--- class: 1
      leaves: n 39 long 31% avg $+18.31 | n 39 long 82% avg $+13.55 | n 39 long 90% avg $+4.16 | n 861 long 100% avg $+5.64

## 11 TICKS - 175 trades since 2025-12-15 re-run on the MNQ ticks (174 found)
   1-minute bars: net $+1,988, avg $+11.43, win 57% | ticks: net $+1,974, avg $+11.34, win 57% | same sign 100% of trades, correlation +1.00
   daily Sharpe on ticks +1.21 (241 days)

## 12 SISTER MARKET - the same recipe trained on ES (MES: costs 0.75 pts a trade)
   AUC 0.512 (z +3.5) | top 5%:   999 trades, win  50%, avg $ -4.24, net $  -4,234, Sharpe -1.10 (shuffled 95% -1.11) | Chrysos yr $   -367 | gross -0.10 pts a trade

## VERDICT - the twelve checks
    1 SIDES      PASS  Sharpe +0.84 vs shuffled-sides 95% +0.84 (p 0.050)
    2 DOSE       FAIL  top 5%: +3.63 pts (day-t +1.0) vs least confident half -0.27
    3 NEIGHBOURS PASS  21/24 books make money; the four next to it: $+5,050, $+4,969, $+3,381, $+1,702
    4 FAMILY     FAIL  Sharpe +0.84 vs best-of-24 bar +1.24 (family-wise p 0.799)
    5 MONTHLY    FAIL  net $+6,266, Sharpe +0.82 vs its shuffled 95% +0.87
    6 SEEDS      PASS  nets $+6,260, $+7,957, $+2,888, $+6,475, $+3,210; median Sharpe +0.79
    7 FILLS      PASS  next open $+6,168, 1 min late $+4,583, costs x2 $+4,070
    8 SPREAD     PASS  without the 10 best $+1,962; roll weeks carry $+301 of $+6,260
    9 NOT BETA   PASS  book $+6,260 vs always long $+4,577 / always short $-8,959
   10 YEARS      PASS  4/5 years > 0, 2022-25 together $+4,077
   11 TICKS      PASS  ticks $+1,974 vs 1-minute $+1,988 on the same 174 trades
   12 SISTER     FAIL  ES AUC z +3.5, top-5% gross -0.10 pts a trade, net $-4,234
   8 of 12 pass -> NOT PROVEN, STILL ALIVE - it beats its own shuffled sides and survives real fills, but luck is not ruled out: only forward trades can decide   (failed: DOSE, FAMILY, MONTHLY, SISTER)

## LUCIDFLEX 50K on the Chrysos year (242 days from 2025-12-12; per micro: $2,041 net, a day $+8.4 +- 107)
   the Chrysos way, 1-minute bars (evaluation at N micros, funded at N/2, 1,000 reshuffles):
      2 micros: pass  74% in 141 d | funded lost   9% | 5 payouts   0% | paid avg $ 1,077
      4 micros: pass  31% in  65 d | funded lost  78% | 5 payouts   0% | paid avg $ 1,949
      6 micros: pass  21% in  47 d | funded lost  89% | 5 payouts   7% | paid avg $ 2,086
      8 micros: pass  16% in  40 d | funded lost  88% | 5 payouts  11% | paid avg $ 2,253
     10 micros: pass  11% in  34 d | funded lost  85% | 5 payouts  15% | paid avg $ 2,318
   the Chrysos way, ticks (evaluation at N micros, funded at N/2, 1,000 reshuffles):
      2 micros: pass  75% in 150 d | funded lost   9% | 5 payouts   0% | paid avg $ 1,047
      4 micros: pass  30% in  63 d | funded lost  78% | 5 payouts   0% | paid avg $ 1,937
      6 micros: pass  19% in  47 d | funded lost  92% | 5 payouts   3% | paid avg $ 2,016
      8 micros: pass  15% in  37 d | funded lost  89% | 5 payouts   9% | paid avg $ 2,172
     10 micros: pass  13% in  34 d | funded lost  86% | 5 payouts  14% | paid avg $ 2,299
   THE JOURNEY (ticks): buy an evaluation ($127), re-buy on a fail, trade the funded account, 120 trading days. Money out within 40 / 60 / 90 days, and what is left after fees.
     eval/funded micros | reshuffled days: out by 40d  60d  90d | net at 120d (share > 0) | REAL order, every start day: out by 60d  90d | net
      2 /  1             |          0%   0%   0% | $   -149 (  0%)       |                    0%   0% | $   -127
      2 /  2             |          0%   0%   1% | $   -121 (  4%)       |                    0%   0% | $   -127
      4 /  2             |          0%   0%   4% | $   -164 ( 10%)       |                    0%   0% | $    -29
      4 /  4             |          0%   1%   6% | $   -104 ( 13%)       |                    0%  11% | $    197
      6 /  3             |          0%   1%   8% | $   -180 ( 16%)       |                    0%   5% | $     10
      6 /  6             |          0%   1%   8% | $   -143 ( 14%)       |                    0%   0% | $   -354
      8 /  4             |          0%   2%   9% | $   -210 ( 17%)       |                    0%   0% | $   -443
      8 /  8             |          0%   2%   8% | $   -191 ( 15%)       |                    0%   0% | $   -443
     10 /  5             |          0%   3%   9% | $   -281 ( 16%)       |                    0%   0% | $   -464
     10 / 10             |          1%   2%   9% | $   -271 ( 15%)       |                    0%   0% | $   -504
     15 /  7             |          1%   3%  10% | $   -407 ( 17%)       |                    0%   0% | $   -670
     15 / 15             |          1%   2%   8% | $   -477 ( 13%)       |                    0%   0% | $   -670
     20 / 10             |          1%   3%   9% | $   -553 ( 15%)       |                    0%   0% | $   -813
     20 / 20             |          1%   2%   8% | $   -619 ( 12%)       |                    0%   0% | $   -813
     for scale - the same days with the average taken out (no edge), 6 / 6: out by 60d 0%, 90d 1%, net $-557 (2% > 0)
   every calendar year in its REAL order (1-minute bars, 6 / 6 micros, every start day with 120 days after it):
     2022: per micro $-485 | out by 60d   0%, 90d   0% | net at 120d $   -688 (0% of starts > 0)
     2023: per micro $+758 | out by 60d  20%, 90d  27% | net at 120d $     14 (50% of starts > 0)
     2024: per micro $+2,729 | out by 60d   9%, 90d  52% | net at 120d $  1,401 (84% of starts > 0)
     2025: per micro $+1,076 | out by 60d   0%, 90d  31% | net at 120d $     37 (53% of starts > 0)
     2026: per micro $+2,183 | out by 60d   0%, 90d   0% | net at 120d $   -339 (0% of starts > 0)
