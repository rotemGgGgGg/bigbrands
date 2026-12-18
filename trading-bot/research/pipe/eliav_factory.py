"""ELIAV FACTORY - the overnight version of eliav_clone: every bot in his STYLE, not just the 24 fixed from his stories.
Style = a few small trades a day on a range break or the pullback after it, a small target, a far stop, maybe a scale-in.
  TRIGGERS (the FIRST of each per window per day, NY windows A 05:45-07:10 / B 09:30-12:30 / C 12:30-15:30):
    BRK2_30 / BRK2_60  fresh 2-minute break of the prior 30 / 60 minutes      BRK1_15 / BRK1_30  the same on 1-minute bars
    PULLBACK           within 15 min after a fresh 30-min break: a candle against the move after a 1-minute gap
    RETEST30           price comes back to the broken 30-min level within 10 min of the break
    x CONT (trade the break's way) / REV (fade it)
  CONFIRMATIONS: up to EF_KMAX (default 4) of 30: structure 5m / 15m / 1H with the trade, ES broke the same way, NQ ahead
    of ES, VWAP side / slope, day / week / yesterday / 09:30 side, 10-min move big / with, 1-minute gap, big-volume bar,
    candle with / against, second break of the window, quiet / wide prior 30 min, big gap today, Monday / Friday,
    window A / B / C
  EXITS (64): target 5 / 10 / 15 / 20 pts x stop 30 / 55 / 80 / 120 x scale-in none / +1 unit 40 pts against
    (exit both at the average + target) x time-out none / 30 min; flat 15:55; stop first when one bar holds both
  = 6 x 2 x 31,931 x 64 = ~24.5 million bots (EF_KMAX=4).  cost 0.5 pt per unit
LOOK-AHEAD FIXED 17 Dec 2026 (first run): "second" counted the window's breaks AFTER the entry, "gapbig" used the 09:30
open before 09:30, "quiet / wide" compared with today's later ranges. The first run's leader (BRK1_15 + second + winA,
96 % on 2025-26) was that leak: the causal rule fires 4 times in 2025-26, not 422 (eliav_one.py).
HONESTY (as night_mega): choose 2018-21 (t >= 3), confirm 2022-24 (t >= 2), HOLDOUT 2025-26 untouched; the same factory
on coin-flip sides counts luck at every stage. The top survivors (ranked WITHOUT the holdout) get the illusion meter
(win rate, green days, longest green streak, worst day) and LucidFlex 50K pass / funded lost on 2025-26 at 2 / 5 / 10 MNQ.
    python pipe\\eliav_factory.py        (NQ + ES 1-minute; ~hours with EF_KMAX=4)  -> pipe\\out\\eliav_factory.md"""
import os, sys, time, itertools, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
from data import load, hm
import prop_shape as PS
from eliav_clone import mss15
WIN = {"A": (hm("05:45"), hm("07:10")), "B": (hm("09:30"), hm("12:30")), "C": (hm("12:30"), hm("15:30"))}; FLAT = hm("15:55")
TRIG = ["BRK2_30", "BRK2_60", "BRK1_15", "BRK1_30", "PULLBACK", "RETEST30"]
CONF = ["mss5", "mss15", "mss1h", "es_brk", "nq_leads", "vwap", "vwslope", "day", "week", "yclose", "o930", "mom_big", "mom_with",
        "gap1m", "bigvol", "candle_with", "candle_against", "second", "quiet", "wide", "gapbig", "monday", "friday", "winA", "winB", "winC",
        "near_round", "atr_hi", "atr_lo", "es_mss15"]
# exits = (target, stop, scale-in levels against the first entry, time-out minutes); the stop is from the FIRST entry.
# EF_EXITS=eliav: his shape - small targets, very far stops, up to two adds (144 exits); default: the 56 of the first runs.
if os.environ.get("EF_EXITS") == "eliav":
    EXITS = [(t, s, a, 0) for t in (3, 5, 8, 10, 15, 20) for s in (40, 55, 80, 120)
             for a in ((), (20,), (40,), (60,), (20, 40), (30, 60)) if all(x < s for x in a)]
else:
    EXITS = [(t, s, ((a,) if a else ()), o) for t in (5, 10, 15, 20) for s in (30, 55, 80, 120) for a in (0, 40) for o in (0, 30) if a < s]
COST = 0.5; L = 400
# The null variance of a bracket: a +tg / -sl bracket on a fair market has variance tg x sl (2 units after a scale-in:
# about 4 x that). A small target with a far stop wins the same amount again and again, so the sample variance of a run of
# winners is ~0 and t explodes (fake data: t 725,603 on 16 trades). t is computed with max(sample var, null var).
VAR0 = np.array([(tg * sl) * (1 + len(ad)) ** 2 for tg, sl, ad, to in EXITS], np.float32)   # units squared
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)


def mss_tf(o, h, l, c, m, tf):
    nb = (m + 1) // tf
    if nb < 6: return 0
    O = o[:nb * tf].reshape(nb, tf)[:, 0]; Hh = h[:nb * tf].reshape(nb, tf).max(1); Lw = l[:nb * tf].reshape(nb, tf).min(1); C = c[:nb * tf].reshape(nb, tf)[:, -1]
    last = 0; sh = sl = None
    for k in range(4, nb):
        j = k - 2
        if Hh[j] > max(Hh[j - 2:j]) and Hh[j] >= max(Hh[j + 1:j + 3]): sh = Hh[j]
        if Lw[j] < min(Lw[j - 2:j]) and Lw[j] <= min(Lw[j + 1:j + 3]): sl = Lw[j]
        if sh is not None and max(O[k], C[k]) > sh and max(O[k - 1], C[k - 1]) <= sh: last = 1
        if sl is not None and min(O[k], C[k]) < sl and min(O[k - 1], C[k - 1]) >= sl: last = -1
    return last


def outcomes_w(s, m, side):
    """P&L in points (per first unit; 2 units after a scale-in) for every exit, entry at the close of minute m, and the
    WORST open P&L reached before the exit (same units, cost included) - a daily loss limit is hit by the open loss, not by
    the final result. Worst uses the minute's full adverse range up to and including the exit minute (conservative)."""
    h, l, c = s["h"], s["l"], s["c"]; e = c[m]; end = min(FLAT, m + L)
    fav = ((h[m + 1:end + 1] - e) if side == 1 else (e - l[m + 1:end + 1])); adv = ((e - l[m + 1:end + 1]) if side == 1 else (h[m + 1:end + 1] - e))
    cl = (c[m + 1:end + 1] - e) * side; n = len(fav); res = np.zeros(len(EXITS), np.float32); wst = np.zeros(len(EXITS), np.float32)
    if n == 0: return res, wst
    cf, ca = np.maximum.accumulate(fav), np.maximum.accumulate(adv)
    first = lambda arr, x: int(np.searchsorted(arr, x)) if arr[-1] >= x else n          # cummax arrays are sorted
    for k, (tg, sl, adds, to) in enumerate(EXITS):
        lim = min(n, to) if to else n; is_ = first(ca, sl); units, avg, pos = 1, 0.0, 0        # avg = average entry, in fav points
        worst = 0.0
        for ai in list(adds) + [None]:
            ia = first(ca, ai) if ai is not None else n                                    # the next add (cummax: in order)
            hit = np.flatnonzero(fav[pos:] >= avg + tg); it = pos + int(hit[0]) if len(hit) else n
            if min(it, ia, is_) >= lim:                                                    # time-out / flat: close out
                worst = min(worst, units * (-min(ca[lim - 1], sl) - avg)); res[k] = units * (cl[lim - 1] - avg) - units * COST; break
            if is_ <= min(it, ia):                                                         # stop first (also on ties)
                worst = min(worst, units * (-sl - avg)); res[k] = units * (-sl - avg) - units * COST; break
            if it < ia:                                                                    # target from the average
                worst = min(worst, units * (-min(ca[it], sl) - avg)); res[k] = units * tg - units * COST; break
            worst = min(worst, units * (-ai - avg))                                        # open loss just before the add
            units += 1; avg = (avg * (units - 1) - ai) / units; pos = ia                   # scale in at -ai
        wst[k] = min(worst - units * COST, res[k])
    return res, wst


def outcomes(s, m, side):
    """P&L in points (per first unit; 2 units after a scale-in) for every exit, entry at the close of minute m."""
    return outcomes_w(s, m, side)[0]


WORST = None   # set by build(): events x 2 sides x exits, the worst open P&L before each exit (points, per first unit)


def build(quiet=False):
    S = [s for s in load("NQ", since="2017-12-01")]; ESd = {s["d"]: s for s in load("ES", since="2017-12-01")}
    ev, O, B, WL = [], [], [], []; t0 = time.time(); rngs = []
    for i in range(1, len(S)):
        s, y = S[i], S[i - 1]; o, h, l, c, v = s["o"], s["h"], s["l"], s["c"], s["v"]
        rngs.append(y["h"][hm("09:30"):hm("16:00")].max() - y["l"][hm("09:30"):hm("16:00")].min())
        if s["d"].year < 2018 or np.ptp(c) == 0: continue
        es = ESd.get(s["d"]); atr = pd.Series(h - l).rolling(20).mean().values; va = pd.Series(v).rolling(20).mean().values
        tp = (h + l + c) / 3; vw = np.cumsum(tp * v) / np.maximum(np.cumsum(v), 1)
        lead = (c / o[0] - 1) - ((es["c"] / es["o"][0] - 1) if es is not None else 0)
        prevc5 = S[i - 5]["c"][-1] if i >= 5 else y["c"][-1]; gap = abs(o[hm("09:30")] - y["c"][hm("16:00") - 1]) > 0.004 * o[hm("09:30")]
        med30 = np.median([np.ptp(y["c"][m - 30:m]) for m in range(hm("06:00"), hm("15:00"), 30)]) or 1.0;   # YESTERDAY (was today = look-ahead)
        dmed = np.median(rngs[-20:]) if rngs else 1.0
        def brk(N, side, m, tf=1):
            if tf == 1:
                up = h[m] > h[m - N:m].max(); dn = l[m] < l[m - N:m].min(); pu = h[m - 1] > h[m - 1 - N:m - 1].max(); pd_ = l[m - 1] < l[m - 1 - N:m - 1].min()
            else:
                if m % 2 == 0: return False
                up = max(h[m - 1:m + 1]) > h[m - 1 - N:m - 1].max(); dn = min(l[m - 1:m + 1]) < l[m - 1 - N:m - 1].min()
                pu = max(h[m - 3:m - 1]) > h[m - 3 - N:m - 3].max(); pd_ = min(l[m - 3:m - 1]) < l[m - 3 - N:m - 3].min()
            return (up and not pu) if side == 1 else (dn and not pd_)
        for wn, (a, b) in WIN.items():
            found = {}; nbrk = {1: 0, -1: 0}
            for m in range(a, b):
                for side in (1, -1):
                    if brk(30, side, m): nbrk[side] += 1
                    cand = []
                    if brk(30, side, m, 2): cand.append("BRK2_30")
                    if brk(60, side, m, 2): cand.append("BRK2_60")
                    if brk(15, side, m): cand.append("BRK1_15")
                    if brk(30, side, m): cand.append("BRK1_30")
                    if "PULLBACK" not in found:
                        rec = any(brk(30, side, j) for j in range(m - 15, m))
                        g = any((l[j] > h[j - 2]) if side == 1 else (h[j] < l[j - 2]) for j in range(m - 2, m + 1))
                        if rec and g and ((c[m] < o[m]) if side == 1 else (c[m] > o[m])): cand.append("PULLBACK")
                    if "RETEST30" not in found:
                        for j in range(m - 10, m):
                            if brk(30, side, j):
                                lv = h[j - 30:j].max() if side == 1 else l[j - 30:j].min()
                                if (l[m] <= lv <= h[m]): cand.append("RETEST30")
                                break
                    for tr in cand:
                        if tr in found: continue
                        found[tr] = (m, side, nbrk[side])            # the count AT the event (was read after the window = look-ahead)
            for tr, (m, side, nb_at) in found.items():
                f = {"mss5": mss_tf(o, h, l, c, m, 5) == side, "mss15": mss15(o, h, l, c, m) == side, "mss1h": mss_tf(o, h, l, c, m, 60) == side,
                     "es_brk": es is not None and ((es["h"][m - 2:m + 1].max() > es["h"][m - 32:m - 2].max()) if side == 1 else (es["l"][m - 2:m + 1].min() < es["l"][m - 32:m - 2].min())),
                     "nq_leads": lead[m] * side > 0 if np.ndim(lead) else False, "vwap": (c[m] - vw[m]) * side > 0, "vwslope": (vw[m] - vw[m - 30]) * side > 0,
                     "day": (c[m] - o[0]) * side > 0, "week": (c[m] - prevc5) * side > 0, "yclose": (c[m] - y["c"][-1]) * side > 0,
                     "o930": m > hm("09:30") and (c[m] - o[hm("09:30")]) * side > 0, "mom_big": (c[m] - c[m - 10]) * side > 2 * atr[m], "mom_with": (c[m] - c[m - 10]) * side > 0,
                     "gap1m": any((l[j] > h[j - 2]) if side == 1 else (h[j] < l[j - 2]) for j in range(m - 2, m + 1)), "bigvol": v[m] > 2 * va[m],
                     "candle_with": (c[m] - o[m]) * side > 0, "candle_against": (c[m] - o[m]) * side < 0, "second": nb_at >= 2,
                     "quiet": np.ptp(c[m - 30:m]) < 0.6 * med30, "wide": np.ptp(c[m - 30:m]) > 1.5 * med30, "gapbig": m >= hm("09:30") and gap,                   # the 09:30 gap is unknown before 09:30 (was look-ahead)
                     "monday": s["d"].weekday() == 0, "friday": s["d"].weekday() == 4, "winA": wn == "A", "winB": wn == "B", "winC": wn == "C",
                     "near_round": abs(c[m] / 100 - round(c[m] / 100)) * 100 <= 10, "atr_hi": rngs[-1] > 1.3 * dmed, "atr_lo": rngs[-1] < 0.7 * dmed,
                     "es_mss15": es is not None and mss15(es["o"], es["h"], es["l"], es["c"], m) == side}
                (a_, wa_), (b_, wb_) = outcomes_w(s, m, side), outcomes_w(s, m, -side)
                ev.append((s["d"], s["d"].year, TRIG.index(tr), side, m)); O.append(np.stack([a_, b_])); WL.append(np.stack([wa_, wb_]))
                B.append(np.array([[bool(f[k]) for k in CONF], [bool(f[k]) for k in CONF]]))
        if i % 300 == 0 and not quiet: print(f"  {s['d'].date()}: {len(ev):,} events, {(time.time() - t0) / 60:.0f} min", flush=True)
    global WORST; WORST = np.array(WL, np.float32)
    E = pd.DataFrame(ev, columns=["d", "year", "trig", "side", "m"]); return E, np.array(O, np.float32), np.array(B, bool)


def combos(nc, kmax): return [()] + [cs for k in range(1, kmax + 1) for cs in itertools.combinations(range(nc), k)]


def run(E, O, Bt, cset, rng):
    ch = (E.year <= 2021).values; cf = ((E.year >= 2022) & (E.year <= 2024)).values; flip = rng.random(len(E)) < 0.5; ne = len(EXITS)
    cnt = {"real": np.zeros(3, np.int64), "placebo": np.zeros(3, np.int64)}; surv = []
    for t in range(len(TRIG)):
        idx = np.flatnonzero(E.trig.values == t)
        if len(idx) < 60: continue
        for mode in (0, 1):                                                      # 0 = trade the break's way, 1 = fade it
            o = O[idx, mode, :]; op = np.where(flip[idx, None], O[idx, 1 - mode, :], o); b = Bt[idx, mode, :]
            cols = []
            for arr in (o, op):
                for per in (ch[idx], cf[idx]):
                    w = per[:, None].astype(np.float32); cols += [arr * w, (arr ** 2) * w, w]
            Y = np.concatenate(cols, 1); K = 2 * ne + 1
            for a in range(0, len(cset), 20000):
                part = cset[a:a + 20000]; M = np.ones((len(part), len(idx)), np.float32)
                for j, cs in enumerate(part):
                    if cs: M[j] = np.logical_and.reduce(b[:, list(cs)], axis=1)
                R = M @ Y
                for kind, k0 in (("real", 0), ("placebo", 2)):
                    st = []
                    for k in (k0, k0 + 1):
                        s1, s2, n = R[:, K * k:K * k + ne], R[:, K * k + ne:K * k + 2 * ne], R[:, K * k + 2 * ne:K * k + 2 * ne + 1]
                        mu = s1 / np.maximum(n, 1); var = np.maximum(np.maximum(s2 / np.maximum(n, 1) - mu ** 2, 1e-9) * n / np.maximum(n - 1, 1), VAR0[None, :])
                        st.append((n.repeat(ne, 1), mu, mu / np.sqrt(var) * np.sqrt(n)))
                    (nc, mc, tc), (nf, mf, tf) = st
                    A = (nc >= 40) & (tc >= 3); Bm = A & (nf >= 20) & (tf >= 2); C = Bm & (mc > 0) & (mf > 0)
                    cnt[kind] += [A.sum(), Bm.sum(), C.sum()]
                    if kind == "real":
                        for j, e in zip(*np.nonzero(C)):
                            surv.append(dict(t=t, mode=mode, conf=" ".join(map(str, part[j])), e=int(e), t_c=float(tc[j, e]), t_f=float(tf[j, e]), n_c=int(nc[j, e])))
            print(f"  {TRIG[t]} {'CONT' if mode == 0 else 'REV'}: real A/B/C {cnt['real']} | placebo {cnt['placebo']}", flush=True)
    return cnt, surv


def name(r):
    tg, sl, ad, to = EXITS[r["e"]]; ad = "/".join(map(str, ad)); cs = [CONF[int(q)] for q in str(r["conf"]).split()] if str(r["conf"]) not in ("", "nan") else []
    return f"{TRIG[r['t']]} {'CONT' if r['mode'] == 0 else 'REV'}" + "".join(" + " + x for x in cs) + f" | +{tg}/-{sl}" + (f" add{ad}" if ad else "") + (f" out{to}m" if to else "")


def series(E, O, Bt, r, days):
    idx = np.flatnonzero(E.trig.values == r["t"]); cs = [int(q) for q in str(r["conf"]).split()] if str(r["conf"]) not in ("", "nan") else []
    if cs: idx = idx[np.logical_and.reduce(Bt[idx, r["mode"]][:, cs], axis=1)]
    x = O[idx, r["mode"], r["e"]]; d = pd.Series(x, index=pd.DatetimeIndex(E.d.values[idx])).groupby(level=0).sum()
    return d.reindex(days), x, E.year.values[idx]


def main():
    t0 = time.time(); kmax = int(os.environ.get("EF_KMAX", 4)); cset = combos(len(CONF), kmax); rng = np.random.default_rng(31)
    say(f"ELIAV FACTORY | {len(TRIG)} triggers x 2 modes x {len(cset):,} confirmation sets x {len(EXITS)} exits = {len(TRIG) * 2 * len(cset) * len(EXITS):,} bots | NQ")
    E, O, Bt = build(); say(f"   {len(E):,} events ({E.d.min().date()} -> {E.d.max().date()}), built in {(time.time() - t0) / 60:.0f} min")
    cnt, surv = run(E, O, Bt, cset, rng)
    say("\n## HOW MANY GOT THROUGH, real vs placebo (coin-flip sides)")
    say(f"   A choose 2018-21, t >= 3     : real {cnt['real'][0]:>12,} | placebo {cnt['placebo'][0]:>12,}")
    say(f"   B + confirm 2022-24, t >= 2   : real {cnt['real'][1]:>12,} | placebo {cnt['placebo'][1]:>12,}  ({cnt['real'][1] / max(1, cnt['placebo'][1]):.1f}x)")
    say(f"   C + positive in both          : real {cnt['real'][2]:>12,} | placebo {cnt['placebo'][2]:>12,}")
    if not surv: say("\nno survivors"); return save()
    D = pd.DataFrame(surv); days = pd.DatetimeIndex(sorted(E.d.unique())); ho = []
    for r in D.to_dict("records"):
        _, x, yr = series(E, O, Bt, r, days); h_ = x[yr >= 2025]
        ho.append((len(h_), h_.mean() if len(h_) else 0.0, h_.mean() / np.sqrt(max(h_.var(ddof=1), VAR0[r['e']])) * np.sqrt(len(h_)) if len(h_) > 9 else np.nan))
    D["n_h"], D["mean_h"], D["t_h"] = zip(*ho)
    say(f"\n## HOLDOUT 2025-26 (no stage saw it): {len(D):,} survivors | positive {100 * (D.mean_h > 0).mean():.0f}% | t >= 2 {100 * (D.t_h >= 2).mean():.0f}%  (coin ~50% / ~2%)")
    top = D.assign(rank=D.t_c + D.t_f).sort_values("rank", ascending=False).drop_duplicates(["t", "mode", "e"]).head(20)
    say("\n## TOP 20 (ranked by choose + confirm t, NOT the holdout) + ILLUSION METER on 2025-26 + LucidFlex 50K")
    for r in top.to_dict("records"):
        d, x, yr = series(E, O, Bt, r, days); hx = x[yr >= 2025]; dh = d[d.index.year >= 2025].dropna()
        g = (dh > 0).values; st_ = best = 0
        for q in g: st_ = st_ + 1 if q else 0; best = max(best, st_)
        cells = []
        for mnq in (2, 5, 10):
            p = (d[d.index.year >= 2025].fillna(0.0) * 2.0 * mnq).values; sts = range(0, max(1, len(p) - 120), 5)
            res = [PS.run_eval(p[s:], 1.0, 0, 0, 1.0) for s in sts]; ok = [z for z in res if z is not None]
            lost = np.mean([PS.run_funded(p[s:], 1.0, 0, 1.0)[0] for s in sts])
            cells.append(f"{mnq}MNQ pass {len(ok) / max(1, len(res)):.0%} lost {lost:.0%}")
        say(f"   {name(r)[:95]:95s} | t {r['t_c']:+.1f}/{r['t_f']:+.1f} | HOLDOUT n {len(hx)} win {np.mean(hx > 0):.0%} {hx.mean():+.1f} pts t {r['t_h']:+.1f} | "
            f"green {g.mean() if len(g) else 0:.0%} streak {best} worst {dh.min() if len(dh) else 0:+.0f} | " + " | ".join(cells))
    D.to_csv(os.path.join(H, "out", "eliav_factory_survivors.csv"), index=False)
    say(f"\ndone in {(time.time() - t0) / 60:.0f} min"); save()


def save():
    os.makedirs(os.path.join(H, "out"), exist_ok=True); open(os.path.join(H, "out", "eliav_factory.md"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")


if __name__ == "__main__":
    main()
