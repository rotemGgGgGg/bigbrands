# HOD / LOD stage 3 — paper forward test, registration

Written 18 Dec 2026, **before** the first forward day (21 Dec 2026). Spec: `PROMPT_STAGE3.md`.

## Locked code (sha256, line endings ignored)
- `stage3_forward.py`: `7cd47cd2c2a4bdaaf9bd6590d079e1c80e9eb0704a19bf746007f21a29f4fb3c`
- `stage2.py` (imported: sweep window, stop limits, trade resolution): `34c5a7222b4e411431fbfed2e219380564720c4baeee50e2b88a6681b1a57690`
- `hodlod.py` (imported: data loading, ATR, sweep): `2eebb5f6395df91c07ced3dad6aaa4f6141900d882d920750eacdd86b439deb9`

`stage3_forward.py` refuses to run if any of the three differ. `stage3_fetch.py` only downloads data and is not locked.

## The rule
Stage 2's rule with one change: the only level is the **09:30 open** (ON high / low removed). Everything else is
unchanged: first sweep after 09:31, inside 09:35-10:59; 5m reclaim in the sweep candle + 2; market entry at the reclaim
close; reversal side; stop beyond the extreme since the sweep + 2 ticks, at least 0.10 ATR, skip above 0.35 ATR; 3R
target; flat 15:55; stop first when stop and target share a minute; one trade a day; cost 0.87 points.

## Decisions the spec left open (fixed now)
1. **No history is evaluated.** Days before 21 Dec 2026 are loaded only to compute ATR (the previous 14 full days).
   The code asserts every evaluated day is on or after 21 Dec 2026.
2. **Data:** NQ.v.0 1-minute from Databento, the same series as `NQ.npz`. `stage3_fetch.py` downloads only new bars
   (price shown first, never above $3). When a minute exists in both files, the newer download wins.
3. **Which days count:** stage 1's "full day" filter (RTH ≥ 370 bars, ≥ 20 bars in the last half hour). Half days
   (for example 24 and 31 Dec) are not evaluated.
4. **The log is rebuilt** from 21 Dec on every run, so it is deterministic. A day appears once its data is complete.
5. **Early stop:** checked **once**, at the 40th trade, on the mean of trades 1-40. Mean < −0.25R → dead.
6. **Decision:** on the first **100** trades only. Alive = mean net R > +0.15 **and** t ≥ 1.65 (mean / (std / √n)).
   Anything else, dead. Trades after the 100th are not used.
7. **A real bug** (code contradicting the written rules) may be fixed only with an entry here (date, what, why). The
   hashes are then updated and the whole forward test is re-run from 21 Dec, which the rebuilt log does by itself.

## A number in the spec that is wrong (the thresholds are left as written)
The spec says 100 trades is "about a year at the 2025-26 pace". It is not. In stage 2, "09:30 open only" had **65 trades
in 2025-26** (about 23 months): roughly **34 a year**. So the early stop (40 trades) comes after about **14 months**,
and the decision (100 trades) after about **3 years**.

For scale: with the R spread of a 3R target (about 1.7-1.8R a trade), t ≥ 1.65 after 100 trades needs a mean of about
**+0.29R**. So the t condition, not the +0.15 one, is the one that binds.

## Checked before registering (fake data only)
On fake data, with a test start date: the 09:30-only trades reproduce stage 2's 09:30 trades exactly (27 of 27), and the
log, status and early-stop logic run end to end. No real data after 27 Nov 2026 has been looked at for this rule.
