"""ELIAV CLONE + ILLUSION METER (17 Dec 2026). Not his exact bot (no rule picks his trades: mimic_factory, 7 M rules,
5/21 at his rate, 1/10 on unseen trades) - a bot in HIS STYLE, with HIS exits, run on 2018-2026, to see what the "98 %"
and "25 years without a losing day" look like on real data.
Everything below is fixed from his stories and the decode (botnq/GROUND_TRUTH.md, LOOP_STATE.md), nothing fitted here:
  windows   05:45-07:10 and 09:30-12:30 New York, at most ONE trade per window (= his ~2 a day), one at a time
  BREAK     a 2-minute bar makes a fresh break of the prior 30-minute high (long) / low (short), with the 15-minute
            market structure (last MSS) pointing the same way; entry at the 2-minute bar's close
  PULLBACK  (mimic_factory's best style rule) within 15 min after a fresh 30-minute break the same way: the last 10
            minutes moved more than 2 x the 20-minute average bar range that way, a 1-minute gap (FVG) that way formed in
            the last 3 minutes, this minute's candle is against the move (the pullback), and NQ is ahead of ES since
            18:00 that way; entry at the minute's close
  exits     target +10 / +15 / +20 points, stop 55 / 80 points (the 16 Dec story: stopped ~80 below, -$3,515 on the day);
            flat 15:55. SCALE-IN: add a second unit 40 points against, exit both at the average + target, stop for both
            at the first entry -/+ the stop
  1-minute bars cannot tell whether the stop or the target came first inside one bar:
            HONEST     = the stop first (what can happen to you)
            HIS VIEW   = the target first (what a careless backtest shows - "25 years without a losing day")
  cost 0.5 point a unit per round trip (MNQ: $1 + spread, in NQ points)
ILLUSION METER per variant (HONEST numbers; the target-first extra shown beside them): win rate, t per trade, average win / loss, green days, the longest green streak, the worst day, P&L by
period; then LucidFlex 50K (prop.RULES) at 2 / 5 / 10 MNQ: evaluations from every 5th day - pass, burned, days; funded
accounts lost within a year.
    python pipe\\eliav_clone.py      (NQ + ES 1-minute, $EDGE_DATA/databento)  -> pipe\\out\\eliav_clone.md"""
import os, sys, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
from data import load, hm
import prop_shape as PS
WIN = ((hm("05:45"), hm("07:10")), (hm("09:30"), hm("12:30"))); FLAT = hm("15:55"); COST = 0.5
TGTS, STOPS = (10, 15, 20), (55, 80); ADD = 40
PER = (("2018-21", 2018, 2021), ("2022-24", 2022, 2024), ("2025-26", 2025, 2026))
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)


def mss15(o, h, l, c, upto):
    """direction of the last 15-minute MSS (body close beyond the last 2-bar fractal) using bars closed by minute upto."""
    nb = (upto + 1) // 15
    if nb < 6: return 0
    O = o[:nb * 15].reshape(nb, 15)[:, 0]; Hh = h[:nb * 15].reshape(nb, 15).max(1); L = l[:nb * 15].reshape(nb, 15).min(1); C = c[:nb * 15].reshape(nb, 15)[:, -1]
    last = 0; sh = sl = None
    for k in range(4, nb):
        j = k - 2
        if Hh[j] > max(Hh[j - 2:j]) and Hh[j] >= max(Hh[j + 1:j + 3]): sh = Hh[j]
        if L[j] < min(L[j - 2:j]) and L[j] <= min(L[j + 1:j + 3]): sl = L[j]
        if sh is not None and max(O[k], C[k]) > sh and max(O[k - 1], C[k - 1]) <= sh: last = 1
        if sl is not None and min(O[k], C[k]) < sl and min(O[k - 1], C[k - 1]) >= sl: last = -1
    return last


def signals(s, es, style):
    o, h, l, c = s["o"], s["h"], s["l"], s["c"]; out = []
    if style == "BREAK":
        for a, b in WIN:
            for m in range(a + 1, b, 2):                                    # 2-minute bars end on odd minutes (18:00 = 0)
                k0 = m - 1; hi2, lo2 = max(h[k0], h[m]), min(l[k0], l[m])
                ph, pl = h[m - 31:m - 1].max(), l[m - 31:m - 1].min()
                pph, ppl = h[m - 33:m - 3].max(), l[m - 33:m - 3].min(); phi2, plo2 = max(h[m - 3], h[m - 2]), min(l[m - 3], l[m - 2])
                side = 1 if (hi2 > ph and not phi2 > pph) else -1 if (lo2 < pl and not plo2 < ppl) else 0
                if side and mss15(o, h, l, c, m) == side: out.append((m, side)); break
    else:
        rng = h - l; atr = pd.Series(rng).rolling(20).mean().values
        brk_u = np.r_[np.zeros(30, bool), [h[m] > h[m - 30:m].max() for m in range(30, len(h))]]
        brk_d = np.r_[np.zeros(30, bool), [l[m] < l[m - 30:m].min() for m in range(30, len(l))]]
        fu = brk_u & ~np.r_[False, brk_u[:-1]]; fd = brk_d & ~np.r_[False, brk_d[:-1]]
        lead = (c / o[0] - 1) - (es["c"] / es["o"][0] - 1) if es is not None else np.zeros(len(c))
        for a, b in WIN:
            for m in range(a, b):
                for side in (1, -1):
                    rec = (fu if side == 1 else fd)[max(0, m - 15):m + 1].any()
                    mom = (c[m] - c[m - 10]) * side > 2 * atr[m]
                    gap = any((l[j] > h[j - 2]) if side == 1 else (h[j] < l[j - 2]) for j in range(m - 2, m + 1))
                    pb = (c[m] < o[m]) if side == 1 else (c[m] > o[m])
                    if rec and mom and gap and pb and lead[m] * side > 0: out.append((m, side)); break
                else: continue
                break
    return out


def trade(s, m, side, tgt, stp, honest, scale):
    h, l, c = s["h"], s["l"], s["c"]; e1 = c[m]; units = 1; avg = e1; sl = e1 - side * stp
    for j in range(m + 1, FLAT + 1):
        if scale and units == 1 and ((l[j] <= e1 - ADD) if side == 1 else (h[j] >= e1 + ADD)):
            units = 2; avg = e1 - side * ADD / 2
        tp = avg + side * tgt
        hs = (l[j] <= sl) if side == 1 else (h[j] >= sl); ht = (h[j] >= tp) if side == 1 else (l[j] <= tp)
        if hs and ht: hs, ht = (True, False) if honest else (False, True)
        if hs: return ((sl - avg) * side - COST) * units
        if ht: return (tgt - COST) * units
    return ((c[FLAT] - avg) * side - COST) * units


def run(S, ESd, style, tgt, stp, honest, scale, cache):
    days, pnl, trades = [], [], []
    for s in S:
        key = (s["d"], style)
        if key not in cache: cache[key] = signals(s, ESd.get(s["d"]), style)
        tot = 0.0; busy = -1
        for m, side in cache[key]:
            if m <= busy: continue
            r = trade(s, m, side, tgt, stp, honest, scale); trades.append(r); tot += r; busy = m
        days.append(s["d"]); pnl.append(tot if cache[key] else np.nan)
    return pd.Series(pnl, index=pd.DatetimeIndex(days)), np.array(trades)


def meter(d, t):
    d = d.dropna(); g = (d > 0).values; streak = best = 0
    for x in g: streak = streak + 1 if x else 0; best = max(best, streak)
    w, lo = t[t > 0], t[t <= 0]
    tt = t.mean() / (t.std(ddof=1) + 1e-12) * np.sqrt(len(t)) if len(t) > 2 else 0.0
    return dict(t=tt, n=len(t), win=(t > 0).mean() if len(t) else np.nan, aw=w.mean() if len(w) else 0, al=lo.mean() if len(lo) else 0,
                green=g.mean() if len(g) else np.nan, streak=best, worst=d.min() if len(d) else 0, tot=t.sum(), yr=d.groupby(d.index.year).sum())


def prop(dpts, mnq):
    p = (dpts.fillna(0.0) * 2.0 * mnq).values; starts = range(0, max(1, len(p) - 260), 5); res = [PS.run_eval(p[s:], 1.0, 0, 0, 1.0) for s in starts]
    passed = [r for r in res if r is not None]; fl = [PS.run_funded(p[s:], 1.0, 0, 1.0)[0] for s in starts]
    return len(passed) / len(res), (np.median(passed) if passed else np.nan), np.mean(fl)


def main():
    S = [s for s in load("NQ", since="2017-12-01") if s["d"].year >= 2018]; ESd = {s["d"]: s for s in load("ES", since="2017-12-01")}
    say(f"ELIAV CLONE + ILLUSION METER | NQ {len(S)} sessions {S[0]['d'].date()} -> {S[-1]['d'].date()} | points per unit, cost {COST} | "
        "HONEST = stop first when a bar holds both, HIS VIEW = target first")
    cache = {}; rows = []
    for style in ("BREAK", "PULLBACK"):
        say(f"\n## {style}")
        say("   exit            | trades  win   avg win  avg loss  t/trade | green days  longest green  worst day | total pts  his-view extra | per year (pts) " + " / ".join(p[0] for p in PER))
        for scale in (False, True):
            for stp in STOPS:
                for tgt in TGTS:
                    d, t = run(S, ESd, style, tgt, stp, True, scale, cache); m = meter(d, t)
                    d2, t2 = run(S, ESd, style, tgt, stp, False, scale, cache)
                    yrs = " / ".join(f"{m['yr'][(m['yr'].index >= a) & (m['yr'].index <= b)].mean():+6.0f}" for _, a, b in PER)
                    nm = f"+{tgt}/-{stp}{' +add' if scale else ''}"
                    say(f"   {nm:15s} | {m['n']:5d} {m['win']:5.0%} {m['aw']:+7.1f} {m['al']:+8.1f} {m['t']:+7.2f} | {m['green']:9.0%} {m['streak']:8d} days {m['worst']:+9.1f} | {m['tot']:+8.0f} {t2.sum() - t.sum():+10.0f}     | {yrs}")
                    rows.append((style, nm, True, d, m))
    say("\n## LUCIDFLEX 50K (prop.RULES) - HONEST view only; evaluation from every 5th day, funded lost within a year")
    for style, nm, honest, d, m in rows:
        if not honest or nm not in ("+15/-80", "+15/-80 +add", "+15/-55", "+10/-80"): continue
        cells = []
        for mnq in (2, 5, 10):
            ps, md, lost = prop(d, mnq); cells.append(f"{mnq:2d} MNQ: pass {ps:4.0%} in {md:4.0f} d, funded lost {lost:4.0%}")
        say(f"   {style:8s} {nm:13s} | " + " | ".join(cells))
    say("\nREAD: the numbers are the HONEST view (stop first when one bar holds both). 'his-view extra' = how many points a careless")
    say("target-first backtest would add. t/trade: |t| < 2 = indistinguishable from luck. The illusion to look at: win rate and")
    say("green streaks against the worst day, the total, and the funded accounts lost.")
    os.makedirs(os.path.join(H, "out"), exist_ok=True); open(os.path.join(H, "out", "eliav_clone.md"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")


if __name__ == "__main__":
    main()
