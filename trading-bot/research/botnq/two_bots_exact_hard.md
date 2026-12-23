TWO BOTS | 25 trades, 12 days | 73 features, 1,153,327 rules, 434,336 fire 3+ times and <= 4 a day | 200 fake lists | 18 s

## his trades hit (of 25): real list vs fake lists
   single <= 2/day: real  7 | fakes median 5, 95th 7, max 8 | fakes >= real 7.5%
   single <= 3/day: real 10 | fakes median 6, 95th 8, max 9 | fakes >= real 0.0%
   single <= 4/day: real 11 | fakes median 8, 95th 9, max 11 | fakes >= real 0.5%
   pair   <= 2/day: real 11 | fakes median 8, 95th 9, max 11 | fakes >= real 0.5%
   pair   <= 3/day: real 13 | fakes median 9, 95th 11, max 12 | fakes >= real 0.0%
   pair   <= 4/day: real 15 | fakes median 11, 95th 12, max 14 | fakes >= real 0.0%

## best pairs on all trades
   <= 2/day | A (1.1/day): brk10 + day + fresh2m60 + h10  ||  B (0.9/day): h06 + mss1m + rec90_15m + vwslope
   <= 2/day | A (1.2/day): bigvol + fresh90 + mss15m + winA  ||  B (0.8/day): cbrk5 + day + fresh2m60 + h10
   <= 3/day | A (2.2/day): fresh2m30 + mss15m + rec90_15m + winA  ||  B (0.8/day): cbrk5 + day + fresh2m60 + h10
   <= 3/day | A (1.6/day): fresh2m60 + mom10big + nq_leads + ny_am  ||  B (1.2/day): bigvol + fresh90 + mss15m + winA
   <= 3/day | A (1.7/day): es_brk15 + fresh2m60 + h10 + rec90_15m  ||  B (1.2/day): bigvol + fresh90 + mss15m + winA
   <= 3/day | A (1.8/day): brk90 + fresh2m60 + mom10big + ny_am  ||  B (1.2/day): bigvol + fresh90 + mss15m + winA
   <= 4/day | A (3.0/day): candle + es_brk30 + fresh2m60 + ny_am  ||  B (0.9/day): h06 + mss1m + rec90_15m + vwslope
   <= 4/day | A (3.0/day): candle + es_brk30 + fresh2m60 + ny_am  ||  B (1.0/day): bigvol + close2m + es_mss15 + h06
   <= 4/day | A (2.3/day): fresh2m60 + mom10big + ny_am + vwap  ||  B (1.2/day): bigvol + fresh90 + mss15m + winA
   <= 4/day | A (2.3/day): fresh2m60 + mom10big + ny_am + vwap  ||  B (1.5/day): bigvol + fresh5 + mss15m + winA

## HOLD-OUT (pair chosen on one part, <= 3/day, mean over all tied best pairs; scored on the other part)
   early -> late : chosen 9/14 | unseen 2.00/11 | fakes unseen mean 0.91, 95th 2.00 | fakes >= real 6%
   late -> early : chosen 8/11 | unseen 2.97/14 | fakes unseen mean 0.93, 95th 2.40 | fakes >= real 2%
   even -> odd   : chosen 9/13 | unseen 2.00/12 | fakes unseen mean 0.76, 95th 2.00 | fakes >= real 6%
   odd -> even   : chosen 10/12 | unseen 1.00/13 | fakes unseen mean 0.84, 95th 2.00 | fakes >= real 41%
   all four together: real 7.97 | fakes mean 3.44, 95th 6.84 | fakes >= real 2.0%

done in 20 s
