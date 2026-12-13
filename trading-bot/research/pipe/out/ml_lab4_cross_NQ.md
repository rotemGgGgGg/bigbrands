ML LAB4 CROSS NQ | label: beats the usual drift | 53,727 decision points kept of 55,536 (2017-12-05 -> 2026-11-27) | 45 features
dropped: 777 dead-market points (half days), 43 contract-roll sessions (last: 2025-09-18, 2025-12-17, 2026-03-18, 2026-06-17, 2026-06-22, 2026-09-16)

## THE BOOK: 30 min, top 5 %, quarterly, seed 0
   model out of sample: AUC 0.523 (z +6.7)
   1,090 trades, win  54%, avg $  3.95, net $   4,310, Sharpe +0.46 (shuffled 95% +0.59) | Chrysos yr $  3,401 | coin-flip sides 95% +0.44
   by year: 2022 $+152 2023 $+513 2024 $-1,166 2025 $+961 2026 $+3,850 | Chrysos year Sharpe +1.89
   gross edge by year (is it always there, or only now?): 2022: 213 trades, +1.48 pts = +1.02 bp (costs 0.88 bp) | 2023: 247 trades, +2.16 pts = +1.52 bp (costs 0.81 bp) | 2024: 232 trades, -1.39 pts = -0.70 bp (costs 0.58 bp) | 2025: 202 trades, +3.50 pts = +1.70 bp (costs 0.49 bp) | 2026: 196 trades, +10.94 pts = +4.05 bp (costs 0.40 bp)
   longs 96% of trades
   by quarter (12/20 green): 2022Q1 +1,091 2022Q2 -711 2022Q3 +89 2022Q4 -317 2023Q1 -299 2023Q2 +464 2023Q3 -556 2023Q4 +903 2024Q1 -331 2024Q2 +57 2024Q3 -629 2024Q4 -264 2025Q1 +107 2025Q2 +923 2025Q3 +464 2025Q4 -534 2026Q1 +1,382 2026Q2 +1,031 2026Q3 +1,030 2026Q4 +407

## 2 DOSE - gross points the model's way by confidence (all out-of-sample decision points; costs are 1.12 points a trade)
   least confident 50%  n 14,638  gross  -0.70 pts (day-t  +3.3)  after costs $  -3.64 a trade
   50-75%               n  7,319  gross  +0.75 pts (day-t  +0.4)  after costs $  -0.74 a trade
   75-90%               n  4,391  gross  +2.06 pts (day-t  +0.2)  after costs $  +1.89 a trade
   90-95%               n  1,465  gross  +1.61 pts (day-t  -0.1)  after costs $  +0.99 a trade
   95-98%               n    878  gross  +2.64 pts (day-t  +0.5)  after costs $  +3.04 a trade
   top 2%               n    586  gross  +1.75 pts (day-t  -0.5)  after costs $  +1.27 a trade

## 3 NEIGHBOURS - every top % x horizon (seed 0, quarterly)
   20 min top  2%:   458 trades, win  51%, avg $  2.45, net $   1,122, Sharpe +0.33 (shuffled 95% +0.33) | Chrysos yr $  1,299
   20 min top  3%:   663 trades, win  50%, avg $  2.72, net $   1,806, Sharpe +0.40 (shuffled 95% +0.45) | Chrysos yr $  2,157
   20 min top  4%:   840 trades, win  52%, avg $  3.70, net $   3,109, Sharpe +0.65 (shuffled 95% +0.68) | Chrysos yr $  1,563
   20 min top  5%: 1,009 trades, win  53%, avg $  3.70, net $   3,737, Sharpe +0.74 (shuffled 95% +0.79) | Chrysos yr $  1,599
   20 min top  6%: 1,162 trades, win  53%, avg $  3.42, net $   3,969, Sharpe +0.71 (shuffled 95% +0.76) | Chrysos yr $  1,072
   20 min top  7%: 1,340 trades, win  53%, avg $  4.56, net $   6,104, Sharpe +0.93 (shuffled 95% +0.98) | Chrysos yr $  1,776
   20 min top  8%: 1,508 trades, win  53%, avg $  3.40, net $   5,126, Sharpe +0.72 (shuffled 95% +0.95) | Chrysos yr $  1,776
   20 min top 10%: 1,886 trades, win  52%, avg $  0.10, net $     190, Sharpe +0.02 (shuffled 95% +0.26) | Chrysos yr $    549
   30 min top  2%:   452 trades, win  54%, avg $  3.65, net $   1,650, Sharpe +0.31 (shuffled 95% +0.60) | Chrysos yr $  1,855
   30 min top  3%:   653 trades, win  54%, avg $  5.82, net $   3,803, Sharpe +0.53 (shuffled 95% +0.65) | Chrysos yr $  2,135
   30 min top  4%:   878 trades, win  54%, avg $  4.70, net $   4,125, Sharpe +0.47 (shuffled 95% +0.64) | Chrysos yr $  3,152
   30 min top  5%: 1,090 trades, win  54%, avg $  3.95, net $   4,310, Sharpe +0.46 (shuffled 95% +0.59) | Chrysos yr $  3,401   <- THE BOOK
   30 min top  6%: 1,248 trades, win  54%, avg $  2.72, net $   3,392, Sharpe +0.34 (shuffled 95% +0.45) | Chrysos yr $  3,262
   30 min top  7%: 1,402 trades, win  54%, avg $  1.33, net $   1,869, Sharpe +0.18 (shuffled 95% +0.33) | Chrysos yr $  3,496
   30 min top  8%: 1,564 trades, win  54%, avg $  2.75, net $   4,301, Sharpe +0.41 (shuffled 95% +0.50) | Chrysos yr $  4,396
   30 min top 10%: 1,918 trades, win  53%, avg $  2.39, net $   4,578, Sharpe +0.41 (shuffled 95% +0.48) | Chrysos yr $  4,266
   45 min top  2%:   303 trades, win  52%, avg $  2.21, net $     668, Sharpe +0.15 (shuffled 95% +0.87) | Chrysos yr $    432
   45 min top  3%:   444 trades, win  52%, avg $ -6.72, net $  -2,985, Sharpe -0.50 (shuffled 95% +0.55) | Chrysos yr $   -866
   45 min top  4%:   583 trades, win  52%, avg $ -3.85, net $  -2,242, Sharpe -0.34 (shuffled 95% +0.62) | Chrysos yr $    -95
   45 min top  5%:   705 trades, win  53%, avg $ -0.54, net $    -378, Sharpe -0.06 (shuffled 95% +0.77) | Chrysos yr $   -177
   45 min top  6%:   840 trades, win  53%, avg $ -1.54, net $  -1,291, Sharpe -0.16 (shuffled 95% +0.65) | Chrysos yr $     82
   45 min top  7%:   981 trades, win  53%, avg $ -0.53, net $    -522, Sharpe -0.06 (shuffled 95% +0.53) | Chrysos yr $    392
   45 min top  8%: 1,098 trades, win  54%, avg $  1.39, net $   1,527, Sharpe +0.16 (shuffled 95% +0.70) | Chrysos yr $  1,212
   45 min top 10%: 1,341 trades, win  54%, avg $  0.75, net $   1,002, Sharpe +0.09 (shuffled 95% +0.53) | Chrysos yr $  1,162

## 4 FAMILY - the best of the 24 books when the model's sides are dealt to the wrong trades (one deal for all books, 1,000 deals)
   95th percentile of that best Sharpe +1.08 (median +0.86) | the book +0.46 -> family-wise p 1.000 | stricter, a separate shuffle per book: +1.03

## 5-6 OTHER WAYS TO TRAIN THE SAME MODEL (30 min, top 5 %)
   re-trained monthly : 1,014 trades, win  54%, avg $  3.90, net $   3,960, Sharpe +0.45 (shuffled 95% +0.52) | Chrysos yr $  3,397
   seed 1             : 1,000 trades, win  53%, avg $  1.33, net $   1,328, Sharpe +0.14 (shuffled 95% +0.31) | Chrysos yr $  1,748
   seed 2             : 1,001 trades, win  53%, avg $  4.59, net $   4,593, Sharpe +0.68 (shuffled 95% +1.11) | Chrysos yr $  2,256
   seed 3             :   988 trades, win  53%, avg $  1.21, net $   1,191, Sharpe +0.14 (shuffled 95% +0.62) | Chrysos yr $  1,824
   seed 4             :   937 trades, win  51%, avg $ -0.03, net $     -24, Sharpe -0.00 (shuffled 95% +0.17) | Chrysos yr $  1,378
   average of 5 seeds :   972 trades, win  52%, avg $  2.12, net $   2,061, Sharpe +0.24 (shuffled 95% +0.63) | Chrysos yr $  2,002
   smaller trees (depth 2): 1,008 trades, win  51%, avg $ -0.64, net $    -646, Sharpe -0.08 (shuffled 95% +0.00) | Chrysos yr $  3,265 | AUC 0.518
   bigger trees (depth 5):   950 trades, win  52%, avg $  4.62, net $   4,393, Sharpe +0.50 (shuffled 95% +0.72) | Chrysos yr $  2,623 | AUC 0.518
   straight-line model   :   938 trades, win  54%, avg $ -3.30, net $  -3,092, Sharpe -0.41 (shuffled 95% +0.11) | Chrysos yr $   -456 | AUC 0.515

## 7 FILLS AND COSTS - the book's trades, entered differently
   at the next minute's open: avg $  3.90, net $   4,248, Sharpe +0.46 | Chrysos yr $  3,402
   one whole minute late    : avg $  2.42, net $   2,635, Sharpe +0.31 | Chrysos yr $  2,529
   costs x 1.5              : avg $  2.83, net $   3,089, Sharpe +0.33 | Chrysos yr $  3,169
   costs x 2                : avg $  1.71, net $   1,868, Sharpe +0.20 | Chrysos yr $  2,938

## 8 SPREAD OF THE PROFIT
   the 10 best trades made $4,761; without them the book nets $-451
   best: 2025-04-09 13:30 $+942 | 2025-04-09 15:00 $+918 | 2025-11-17 09:30 $+458 | 2022-09-21 14:30 $+447 | 2024-12-18 14:00 $+371
   contract-roll weeks (day 5-22 of Mar/Jun/Sep/Dec): 220 trades, net $+385, avg $+1.75 | other weeks: 870 trades, net $+3,925, avg $+4.51
   biggest 1-minute jumps inside a hold: 2025-04-09 13:30 0.90% $+942 | 2025-04-10 12:45 0.77% $-77 | 2023-03-13 09:30 0.64% $+172

## 9 LONG / SHORT
   longs 1042: net $+4,089, avg $+3.92 | shorts 48: net $+221, avg $+4.60
   the same entries always long $+3,653, always short $-8,536; the book $+4,310
   by time of day: 09:30-10:30 n 235 $+178 | 10:30-12:00 n 277 $+153 | 12:00-14:00 n 330 $+2,129 | 14:00-16:00 n 248 $+1,850

## WHAT THE MODEL KNOWS (30 min)
   without levels   : AUC +0.0074 lower | its top-5% book: net $  -2,155, Sharpe -0.29
   without micro    : AUC +0.0054 lower | its top-5% book: net $   3,347, Sharpe +0.37
   without calendar : AUC +0.0045 lower | its top-5% book: net $   4,610, Sharpe +0.50
   without vol      : AUC +0.0039 lower | its top-5% book: net $   3,883, Sharpe +0.45
   without momentum : AUC +0.0033 lower | its top-5% book: net $   2,026, Sharpe +0.26
   without flags    : AUC +0.0018 lower | its top-5% book: net $   2,642, Sharpe +0.28
   single features, AUC lost when shuffled out of sample: d_pdc +0.0053, since18 +0.0051, since930 +0.0050, d_onh +0.0046, d_pdh +0.0043, y2 +0.0031, vol_reg +0.0031, o_r60 +0.0028, gap +0.0027, day_rng +0.0026
   the rule in words - a small tree that imitates WHEN the book goes long (class 1) or short (class 0); r = move so far / yesterday's range:
      |--- d_pdl <= -0.58
      |   |--- class: 0
      |--- d_pdl >  -0.58
      |   |--- d_pdc <= -0.50
      |   |   |--- class: 1
      |   |--- d_pdc >  -0.50
      |   |   |--- o_d_pdl <= 2.52
      |   |   |   |--- class: 1
      |   |   |--- o_d_pdl >  2.52
      |   |   |   |--- class: 1
      leaves: n 62 long 50% avg $-11.76 | n 43 long 81% avg $+11.07 | n 942 long 100% avg $+4.51 | n 43 long 88% avg $+7.32

## 11 TICKS - 207 trades since 2025-12-15 re-run on the MNQ ticks (207 found)
   1-minute bars: net $+3,401, avg $+16.43, win 61% | ticks: net $+3,417, avg $+16.51, win 61% | same sign 99% of trades, correlation +1.00
   daily Sharpe on ticks +1.90 (241 days)

## 12 SISTER MARKET - the same recipe trained on ES (MES: costs 0.75 pts a trade)
   AUC 0.514 (z +4.1) | top 5%: 1,044 trades, win  51%, avg $ -2.33, net $  -2,430, Sharpe -0.65 (shuffled 95% -0.70) | Chrysos yr $   -543 | gross +0.28 pts a trade

## VERDICT - the twelve checks
    1 SIDES      FAIL  Sharpe +0.46 vs shuffled-sides 95% +0.59 (p 0.204)
    2 DOSE       FAIL  top 5%: +2.29 pts (day-t -0.2) vs least confident half -0.70
    3 NEIGHBOURS FAIL  19/24 books make money; the four next to it: $+4,125, $+3,392, $+3,737, $-378
    4 FAMILY     FAIL  Sharpe +0.46 vs best-of-24 bar +1.08 (family-wise p 1.000)
    5 MONTHLY    FAIL  net $+3,960, Sharpe +0.45 vs its shuffled 95% +0.52
    6 SEEDS      FAIL  nets $+4,310, $+1,328, $+4,593, $+1,191, $-24; median Sharpe +0.14
    7 FILLS      PASS  next open $+4,248, 1 min late $+2,635, costs x2 $+1,868
    8 SPREAD     FAIL  without the 10 best $-451; roll weeks carry $+385 of $+4,310
    9 NOT BETA   PASS  book $+4,310 vs always long $+3,653 / always short $-8,536
   10 YEARS      PASS  4/5 years > 0, 2022-25 together $+459
   11 TICKS      PASS  ticks $+3,417 vs 1-minute $+3,401 on the same 207 trades
   12 SISTER     PASS  ES AUC z +4.1, top-5% gross +0.28 pts a trade, net $-2,430
   5 of 12 pass -> NOT PROVEN - DEAD: it does not beat chance, or does not survive real fills   (failed: SIDES, DOSE, NEIGHBOURS, FAMILY, MONTHLY, SEEDS, SPREAD)

## LUCIDFLEX 50K on the Chrysos year (242 days from 2025-12-12; per micro: $3,401 net, a day $+14.1 +- 118)
   the Chrysos way, 1-minute bars (evaluation at N micros, funded at N/2, 1,000 reshuffles):
      2 micros: pass  91% in 104 d | funded lost   4% | 5 payouts   0% | paid avg $ 1,994  <- bar without days
      4 micros: pass  48% in  62 d | funded lost  28% | 5 payouts   0% | paid avg $ 3,751
      6 micros: pass  28% in  49 d | funded lost  46% | 5 payouts   0% | paid avg $ 3,984
      8 micros: pass  23% in  45 d | funded lost  52% | 5 payouts   0% | paid avg $ 3,767
     10 micros: pass  19% in  40 d | funded lost  55% | 5 payouts  45% | paid avg $ 4,370
   the Chrysos way, ticks (evaluation at N micros, funded at N/2, 1,000 reshuffles):
      2 micros: pass  89% in 108 d | funded lost   4% | 5 payouts   0% | paid avg $ 1,988  <- bar without days
      4 micros: pass  47% in  63 d | funded lost  30% | 5 payouts   0% | paid avg $ 3,669
      6 micros: pass  29% in  48 d | funded lost  46% | 5 payouts   0% | paid avg $ 3,874
      8 micros: pass  23% in  43 d | funded lost  52% | 5 payouts   0% | paid avg $ 3,740
     10 micros: pass  20% in  39 d | funded lost  54% | 5 payouts  45% | paid avg $ 4,401
   THE JOURNEY (ticks): buy an evaluation ($127), re-buy on a fail, trade the funded account, 120 trading days. Money out within 40 / 60 / 90 days, and what is left after fees.
     eval/funded micros | reshuffled days: out by 40d  60d  90d | net at 120d (share > 0) | REAL order, every start day: out by 60d  90d | net
      2 /  1             |          0%   0%   2% | $   -100 (  6%)       |                    0%   0% | $   -127
      2 /  2             |          0%   0%   4% | $    -11 ( 13%)       |                    0%   0% | $   -127
      4 /  2             |          0%   1%   8% | $     17 ( 21%)       |                    7%  27% | $     51
      4 /  4             |          0%   2%  10% | $    167 ( 24%)       |                   12%  27% | $     74
      6 /  3             |          0%   2%  12% | $     66 ( 26%)       |                   12%  27% | $    -78
      6 /  6             |          0%   3%  12% | $    146 ( 25%)       |                   12%  30% | $    671
      8 /  4             |          0%   2%  12% | $     41 ( 25%)       |                   15%  27% | $    -60
      8 /  8             |          0%   3%  12% | $     73 ( 23%)       |                   15%  30% | $    670
     10 /  5             |          0%   2%  12% | $     -6 ( 23%)       |                   15%  27% | $    372
     10 / 10             |          0%   3%  12% | $      7 ( 22%)       |                   15%  30% | $    679
     15 /  7             |          0%   3%  11% | $   -229 ( 21%)       |                   15%  25% | $    338
     15 / 15             |          1%   3%  10% | $   -273 ( 18%)       |                   15%  25% | $    292
     20 / 10             |          0%   3%  10% | $   -364 ( 18%)       |                   15%  25% | $    246
     20 / 20             |          1%   3%  10% | $   -397 ( 16%)       |                   15%  25% | $    201
     for scale - the same days with the average taken out (no edge), 6 / 6: out by 60d 0%, 90d 1%, net $-644 (2% > 0)
   every calendar year in its REAL order (1-minute bars, 6 / 6 micros, every start day with 120 days after it):
     2022: per micro $+152 | out by 60d   1%, 90d   1% | net at 120d $   -889 (1% of starts > 0)
     2023: per micro $+513 | out by 60d   0%, 90d   0% | net at 120d $   -274 (0% of starts > 0)
     2024: per micro $-1,166 | out by 60d   0%, 90d   0% | net at 120d $   -493 (0% of starts > 0)
     2025: per micro $+961 | out by 60d   2%, 90d  22% | net at 120d $     89 (48% of starts > 0)
     2026: per micro $+3,850 | out by 60d  14%, 90d  23% | net at 120d $    436 (31% of starts > 0)
