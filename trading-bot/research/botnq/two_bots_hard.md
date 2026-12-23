TWO BOTS | 21 trades, 11 days | 73 features, 1,153,327 rules, 404,749 fire 3+ times and <= 4 a day | 200 fake lists | 14 s

## his trades hit (of 21): real list vs fake lists
   single <= 2/day: real  5 | fakes median 5, 95th 6, max 7 | fakes >= real 74.5%
   single <= 3/day: real  5 | fakes median 6, 95th 7, max 8 | fakes >= real 99.5%
   single <= 4/day: real  6 | fakes median 7, 95th 8, max 9 | fakes >= real 98.5%
   pair   <= 2/day: real  7 | fakes median 7, 95th 8, max 10 | fakes >= real 85.0%
   pair   <= 3/day: real  8 | fakes median 9, 95th 10, max 12 | fakes >= real 93.5%
   pair   <= 4/day: real  8 | fakes median 10, 95th 11, max 12 | fakes >= real 100.0%

## best pairs on all trades
   <= 2/day | A (0.6/day): bigvol + fresh2m30 + fresh90 + winA  ||  B (0.8/day): gap1m + h07 + pullback + winA
   <= 2/day | A (0.6/day): bigvol + fresh2m30 + fresh90 + winA  ||  B (1.1/day): close3m + fresh2m30 + mom10big + ny_am
   <= 3/day | A (1.8/day): brk90 + fresh2m30 + vwslope + winA  ||  B (1.1/day): close3m + fresh2m30 + mom10big + ny_am
   <= 3/day | A (1.9/day): bigvol + day + fresh2m60 + mss15m  ||  B (0.8/day): gap1m + h07 + pullback + winA
   <= 3/day | A (1.9/day): bigvol + day + fresh2m60 + mss15m  ||  B (1.1/day): close3m + fresh2m30 + mom10big + ny_am
   <= 3/day | A (0.6/day): bigvol + fresh2m30 + fresh90 + winA  ||  B (2.4/day): es_brk30 + es_mss15 + fresh2m60 + ny_am
   <= 4/day | A (3.1/day): brk3m60 + close2m + vwslope + winA  ||  B (0.3/day): brk3m60 + es_brk30 + fresh2m30 + h11
   <= 4/day | A (3.1/day): brk3m60 + close2m + vwslope + winA  ||  B (0.5/day): brk10 + cbrk3m30 + h10 + pullback
   <= 4/day | A (1.8/day): brk90 + fresh2m30 + vwslope + winA  ||  B (1.1/day): close3m + fresh2m30 + mom10big + ny_am
   <= 4/day | A (1.8/day): brk90 + fresh2m30 + vwslope + winA  ||  B (1.9/day): candle + es_mss15 + fresh2m60 + ny_am

## HOLD-OUT (pair chosen on one part, <= 3/day, mean over all tied best pairs; scored on the other part)
   early -> late : chosen 4/11 | unseen 1.76/10 | fakes unseen mean 0.95, 95th 2.20 | fakes >= real 12%
   late -> early : chosen 5/10 | unseen 0.88/11 | fakes unseen mean 0.76, 95th 1.75 | fakes >= real 36%
   even -> odd   : chosen 6/11 | unseen 0.71/10 | fakes unseen mean 0.76, 95th 1.67 | fakes >= real 51%
   odd -> even   : chosen 4/10 | unseen 2.00/11 | fakes unseen mean 0.93, 95th 2.00 | fakes >= real 8%
   all four together: real 5.35 | fakes mean 3.40, 95th 5.50 | fakes >= real 6.5%

done in 16 s
