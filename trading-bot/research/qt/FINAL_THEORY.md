# My final theory — built from the QT / Atlantis material, then kept only what the data supports

**Data:** NQ/MNQ 1-min 2020–2026 (Databento); ES/YM from Yahoo (1h 2024–26, 5m Aug–Oct 2026).
Costs $2.50 per MNQ round trip. Every rule chosen on 2020–23 and checked on 2024–26.

## What the QT material claims vs what the data shows
| Idea from the material | Test | Result |
|---|---|---|
| SMT / SSMT (NQ vs ES/YM) at 90m, session, daily, weekly cycles | 516–1,938 events per test | 47–52 % — no edge |
| Hidden SMT, YM "weak asset" rule | same | no edge |
| AMDX: Q2 manipulation → Q3 distribution | 1,226 days | 49.5–52.8 % — no edge |
| True Open premium/discount, STS | 1,700 days | no edge (STS edge was my look-ahead bug) |
| Weekly cycle (Mon/Tue extremes), monthly week 3 | 7 years | not as described |
| PSP (1h) | 344 lows | 59 % long — but PSP highs fail → likely bull drift |
| Sweep of liquidity then reclaim → reversal | daily & weekly | longs ≈ baseline; shorts lose |

## The theory the data supports: "momentum inside the day, reversal between days"
1. **Inside the session, abnormal moves continue.** When price leaves its normal intraday noise band, it keeps going
   (Noise-Area, 976 trades, 7/7 years) — and a strong day keeps going in the afternoon (15:00–15:30, 6/7 years).
2. **Between days, sell-side liquidity taken on the daily scale gets bought.** After a day that falls >1 %, the next
   morning (09:30→12:00) rises on average (+$27/trade, 6/7 years, in- and out-of-sample positive).
3. **Time quarters and SMT do not predict direction** in NQ — time windows matter only as *when* momentum shows up.

## The book (1 MNQ per leg)
| Book | Net 2020–26 | Max DD | Sharpe | Years + | Lucid pass (IS / OOS) | EV per attempt (IS / OOS) |
|---|---|---|---|---|---|---|
| Noise-Area + Afternoon momentum | $38,860 | −$3,476 | 1.47 | 7/7 | 68 % / 87 % | +$1,380 / +$786 |
| + Rebound leg | $47,724 | −$4,071 | 1.59 | 7/7 | 65 % / 70 % | +$1,075 / +$895 |
Rebound is uncorrelated with the other two (0.03) — better Sharpe, but its no-stop morning swings lower the prop pass rate.

## ICT Quarterly Theory spec (user, 4 videos) - ictq.py, NQ + ES 2011-26, run as the spec's own section 11 protocol
H-02 (>= 1 inter-day SMT a week beyond the TWO): real 60-66 % of weeks vs 98 % with ES from random days -> DEAD (and
correlated markets diverge LESS often than unrelated ones; the 'must happen' claim is false).
Baseline (5-min close SMT vs the previous sequence, trade the strong market, structural stop, 3R): 90-min sequences
2012-22 -0.167 R (t -13, 16,277 signals) | 2023-24 -0.111 | 2025-26 -0.016; 180-min -0.151 | -0.183 | -0.041.
Spec 8.1: 'HTF DOL swept' cells beat 'unswept' cells in most periods (Tal's gate has the right sign) but stay <= 0 except
2025-26 (+0.04..+0.12, t <= 1.6). Filters: none positive on 2023-24. Final books: 90-min (target exists + compass A)
2025-26 -0.024 R (liquidity target), beats 60 % of random-ES nulls; 180-min (HTF swept + door) 2025-26 +0.43 / +0.48 R on
56 trades, t 1.0 / 1.9, 2023-24 -0.34 / +0.17 -> NOT ALIVE in both. PSP candle: too few (56-119 a period), negative 2023-24.
H-01 (2 closes below 1 -> expansion): candle 3 moves AGAINST the call in 2012-22 (t -3.7), ~0 after -> DEAD.
Verdict: the framework as specified has no tradable edge on NQ/ES 1-min data; the only consistent piece is the sign of
G-01 (signals after the higher-timeframe level is taken lose less).
