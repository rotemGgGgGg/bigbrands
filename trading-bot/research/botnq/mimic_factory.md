MIMIC FACTORY | 21 trades on 11 days | 11,280 events (minute x side) | 62 features | rules = AND of up to 5
   ceiling: events that can hit each trade (any rule): 21/21

## REAL - 7,068,621 rules | best hits at each signal rate (his bot ~2-3 a day)
   <=  2/day:  5/21  bigvol + day + fresh2m60 + mss15m  (1.9/day)
   <=  3/day:  5/21  bigvol + fresh2m30 + mss15m  (2.5/day)
   <=  5/day:  6/21  brk90 + cbrk10 + mss15m + winA  (5.0/day)
   <= 10/day:  8/21  candle + day + fresh2m30 + fresh2m60  (10.0/day)
   <= 20/day:  9/21  candle + day + fresh2m30  (14.5/day)

## TOP RULES with his selection (first per window / two a day / 15-min cooldown)
    9/21 at 11.5/day | cool15 | es_brk30 + gap1m + mom10 + pullback + vwap
    9/21 at 12.7/day | cool15 | gap1m + mom10 + mss1m + pullback + vwap
    8/21 at  5.8/day | cool15 | gap1m + mom10big + mss5m + nq_leads + pullback
    8/21 at  6.0/day | cool15 | gap1m + mom10big + nq_leads + pullback + rec60_15m
    8/21 at  6.7/day | cool15 | es_brk30 + gap1m + mom10big + nq_leads + pullback
    8/21 at  6.9/day | cool15 | gap1m + mom10big + nq_leads + pullback + vwap
    8/21 at  7.0/day | cool15 | es_brk15 + gap1m + mom10big + nq_leads + pullback
    8/21 at 11.5/day | cool15 | es_brk30 + gap1m + mss1m + pullback + vwap
    6/21 at  5.7/day | cool15 | brk5 + candle + day + fresh2m30 + mom10big
    6/21 at  5.7/day | cool15 | brk30 + candle + day + fresh2m30 + mom10big
    6/21 at  5.7/day | cool15 | brk15 + candle + day + fresh2m30 + mom10big
    6/21 at  5.7/day | cool15 | brk10 + candle + day + fresh2m30 + mom10big
    6/21 at  8.5/day | cool15 | candle + day + es_brk15 + fresh2m30 + vwap
    6/21 at  9.0/day | cool15 | candle + day + es_brk15 + fresh2m30 + rec5_15m
    6/21 at  9.0/day | cool15 | candle + day + es_brk15 + fresh2m30 + rec30_15m

## UNSEEN - chosen on 16-20 Nov (11 trades), scored on 23 Nov - 2 Dec (10 trades)
   train  4/11 | unseen  1/10 | es_brk15 + fresh2m30 + ny_am + week
   train  4/11 | unseen  1/10 | fresh2m30 + ny_am + week + winB
   train  4/11 | unseen  1/10 | fresh2m30 + ny_am + week
   train  4/11 | unseen  1/10 | fresh2m30 + ny_am + rec5_15m + week
   train  4/11 | unseen  1/10 | fresh2m30 + ny_am + rec30_15m + week

## FAKE LISTS - the same factory (AND of up to 3) on 20 fake trade lists (his days and sides, times moved 45-180 min)
   <=  2/day: real  4/21 | fakes median 2, 95th pct 2, max 2 | real beats 100%
   <=  3/day: real  5/21 | fakes median 2, 95th pct 3, max 3 | real beats 100%
   <=  5/day: real  5/21 | fakes median 3, 95th pct 3, max 4 | real beats 100%
   <= 10/day: real  7/21 | fakes median 3, 95th pct 5, max 5 | real beats 100%
   <= 20/day: real  9/21 | fakes median 4, 95th pct 6, max 6 | real beats 100%
   A match means something only where the real list clearly beats the fakes (>= 95 %).

done in 9 min
