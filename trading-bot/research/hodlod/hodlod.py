"""HOD / LOD — measurement only (stage 1). The spec is PROMPT.md in this folder: measure, do not build, do not optimise.
Every parameter is fixed in advance; where the spec lists several values all of them are reported side by side.

Data: Databento NQ and ES 1-minute ($EDGE_DATA/databento/NQ.npz, ES.npz - the same files sp_vol.py uses), New York time,
sessions 18:00 -> 17:00 (1,380 minutes, forward-filled inside the session). Short days (holidays, half days) are dropped
from every statistic. Every table is split into 2011-19 / 2020-22 / 2023-24 / 2025-26; the criterion is consistency across
the four, not the overall mean. ATR = mean RTH range (high - low) of the 14 previous full days.

    python hodlod\\hodlod.py              (~20-40 min)  -> hodlod\\RESULTS.md
    python hodlod\\hodlod.py --quick      (every 3rd day, for a fast look)

The run has three passes:
  1. real data: Q1-Q5 + the causality check
  2. engine check A: the same Q3 / Q4b on a random walk with NQ's U-shaped intraday volatility (ES = correlated walk,
     rho 0.9). Expect: real levels = their shifted twins, trades = minus the costs.
  3. engine check B: the same walk with a planted pattern (after the first PDH sweep 08:30-11:00 the price drifts down
     0.5 ATR over 60 minutes). Expect: PD stands out from its twins.

Definitions that the spec leaves open (decided here, before any result, and never tuned):
  - a sweep needs the price to come from the other side: up-sweep = high >= level and the previous close < level
    (touch counts); down-sweep = low <= level and the previous close > level. Opens can be swept from either side.
  - Q3 "the extreme made after the sweep": the furthest price from the sweep minute to the end of the reclaim window
    (the sweep's 5m candle + the next two), capped at 11:00. "Became the HOD/LOD" = no price beyond it until 16:00.
  - Q3 MFE / MAE are measured from the level price, sweep minute to 16:00, in ATR.
  - Q2 and Q3 pool HOD with LOD (PDH with PDL, Asia H with Asia L, ...): the rate is "% of day extremes".
  - equal highs / lows: the tolerance is fixed in points (NQ 2.0, ES 0.5); "24 hours" = 1,440 session minutes from the
    first swing; the level lives from the second swing's confirmation (the close of the 5m candle after it) until it is
    swept or expires. Each second swing pairs with its nearest qualifying first swing.
  - Q4b: the extreme candle is re-chosen at each candle close for 30 minutes after the sweep (the limit then moves);
    the order is cancelled at sweep + 30 min if unfilled. In the fill minute only the stop counts. One trade per
    direction per day: the earliest fill. Costs = 0.5 tick a side + MNQ commission $1.24 round trip = 0.87 points.
"""
import os, sys, math, argparse, numpy as np, pandas as pd

DATA = os.path.join(os.path.expanduser(os.environ.get("EDGE_DATA", "~/edge-data")), "")
H_ = os.path.dirname(os.path.abspath(__file__))
NY = "America/New_York"
N = 1380                       # session minutes, 18:00 = 0
R0, R1 = 930, 1320             # RTH 09:30-16:00
W0, W1 = 870, 1020             # Q3 window 08:30-11:00
EXIT = 1315                    # 15:55
TICK = 0.25
COST = 2 * 0.5 * TICK + 1.24 / 2.0
PER = [("2011-19", 2011, 2019), ("2020-22", 2020, 2022), ("2023-24", 2023, 2024), ("2025-26", 2025, 2100)]
PN = [p[0] for p in PER]
EQ_TOL = {"NQ": 2.0, "ES": 0.5}
FAM = ["PD", "ASIA", "LON25", "LON06", "ON", "EQ", "OP18", "OP00", "OP0830", "OP0930", "OP1000"]
FAM_HE = {"PD": "PDH/PDL", "ASIA": "Asia H/L", "LON25": "London 02-05", "LON06": "London 00-06", "ON": "ON H/L",
          "EQ": "Equal H/L", "OP18": "18:00 open", "OP00": "Midnight open", "OP0830": "08:30 open", "OP0930": "09:30 open",
          "OP1000": "10:00 open", "ANY": "any level"}
SHIFTS = (-0.5, -0.25, 0.25, 0.5)
UNI = ["real", "-0.5", "-0.25", "+0.25", "+0.5", "random"]   # universe 0 = the real levels, 1-4 shifted twins, 5 random
KS = (0.05, 0.10, 0.20)
TGT = (3, 5, 10, 15)
OUT = []


def say(x=""):
    print(x, flush=True); OUT.append(x)


def per_of(year):
    for i, (_, a, b) in enumerate(PER):
        if a <= year <= b: return i
    return -1


def table(head, rows):
    say("| " + " | ".join(head) + " |"); say("|" + "---|" * len(head))
    for r in rows: say("| " + " | ".join(str(x) for x in r) + " |")
    say()


def pc(x, n):
    return f"{100 * x / n:.1f}" if n else "-"


# ---------------------------------------------------------------- data
def load(mk, root=None):
    z = np.load((root or DATA) + f"databento/{mk}.npz")
    t = pd.to_datetime(z["t"].astype(np.int64) * 60, unit="s", utc=True).tz_convert(NY).tz_localize(None)
    sess = (t + pd.Timedelta(hours=6)).normalize()
    m = np.asarray((t.hour * 60 + t.minute - 1080) % 1440)
    keep = m < N
    days, code = np.unique(np.asarray(sess)[keep], return_inverse=True)
    nS = len(days); A = {}
    for k in "ohlc":
        a = np.full(nS * N, np.nan); a[code * N + m[keep]] = z[k][keep].astype(float); A[k] = a.reshape(nS, N)
    real = ~np.isnan(A["c"])
    C = pd.DataFrame(A["c"]).ffill(axis=1).bfill(axis=1).values
    O, H, L = [np.where(np.isnan(A[k]), C, A[k]) for k in "ohl"]
    d = pd.DatetimeIndex(days)
    valid = (d.weekday < 5) & (real[:, R0:R1].sum(1) >= 370) & (real[:, 1290:R1].sum(1) >= 20) & (real.sum(1) >= 600)
    return derive(dict(d=d, O=O, H=H, L=L, C=C, valid=np.asarray(valid), mk=mk))


def derive(D):
    O, H, L, C = D["O"], D["H"], D["L"], D["C"]; nS = len(C)
    CP = np.empty_like(C); CP[:, 1:] = C[:, :-1]; CP[1:, 0] = C[:-1, -1]; CP[0, 0] = O[0, 0]
    rhi, rlo = H[:, R0:R1].max(1), L[:, R0:R1].min(1)
    atr = np.full(nS, np.nan); vi = np.where(D["valid"])[0]
    for i, s in enumerate(vi):
        if i >= 14: atr[s] = (rhi - rlo)[vi[i - 14:i]].mean()
    D.update(CP=CP, rhi=rhi, rlo=rlo, atr=atr, per=np.array([per_of(y) for y in D["d"].year]),
             idx={dd: s for s, dd in enumerate(D["d"])})
    return D


# ---------------------------------------------------------------- levels (each one only from data finished before use)
def eq_levels(H, L, s, tol):
    """equal highs / lows on 5m from sessions s-2..s; returns those alive during session s: (fam, side, price, a0, a1)"""
    if s < 2: return []
    out = []
    for side, X, sg in (("H", H, 1.0), ("L", L, -1.0)):
        w = sg * X[s - 2:s + 1].ravel()
        with np.errstate(invalid="ignore"):
            b5 = w.reshape(-1, 5).max(1)
            k = np.arange(1, len(b5) - 1)
            sw = k[(b5[k] > b5[k - 1]) & (b5[k] > b5[k + 1])]
        seen = []
        for ib in range(1, len(sw)):
            b = sw[ib]
            for ia in range(ib - 1, -1, -1):
                a = sw[ia]
                if 5 * (b - a) > 1440: break
                mid = b5[a + 1:b].max() if b > a + 1 else -np.inf
                if mid > b5[b] + tol: break
                lev = max(b5[a], b5[b])
                if abs(b5[a] - b5[b]) <= tol and mid < lev:
                    conf, exp = 5 * (b + 2), 5 * a + 1440
                    if conf < 3 * N and exp > 2 * N:
                        with np.errstate(invalid="ignore"):
                            tk = np.nonzero(w[conf:] >= lev)[0]
                        taken = conf + tk[0] if len(tk) else 10 ** 9
                        a0, a1 = max(conf - 2 * N, 0), min(exp - 2 * N, N)
                        if taken >= 2 * N and a0 < a1 and not any(abs(lev - x) < TICK / 2 for x in seen):
                            seen.append(lev); out.append(("EQ", side, sg * lev, a0, a1))
                    break
    return out


def levels(D, s, H=None, L=None, O=None):
    H = D["H"] if H is None else H; L = D["L"] if L is None else L; O = D["O"] if O is None else O
    out = [("PD", "H", H[s - 1, R0:R1].max(), 0, N), ("PD", "L", L[s - 1, R0:R1].min(), 0, N)]
    with np.errstate(invalid="ignore"):
        for f, a, b in (("ASIA", 0, 360), ("LON25", 480, 660), ("LON06", 360, 720), ("ON", 0, 930)):
            out += [(f, "H", np.max(H[s, a:b]), b, N), (f, "L", np.min(L[s, a:b]), b, N)]
    for f, mm in (("OP18", 0), ("OP00", 360), ("OP0830", 870), ("OP0930", 930), ("OP1000", 960)):
        out.append((f, "O", O[s, mm], mm + 1, N))
    return out + eq_levels(H, L, s, EQ_TOL[D["mk"]])


def universes(D, s, lev, rng):
    atr = D["atr"][s]; ph, pl = D["rhi"][s - 1], D["rlo"][s - 1]
    U = [lev]
    for sh in SHIFTS: U.append([(f, sd, v + sh * atr, a0, a1) for f, sd, v, a0, a1 in lev])
    U.append([(f, sd, rng.uniform(pl, ph), a0, a1) for f, sd, v, a0, a1 in lev])
    return U


def first_cross(Hs, Ls, CPs, side, v, a0, a1):
    j, d = -1, 0
    if side in "HO":
        u = np.nonzero((Hs[a0:a1] >= v) & (CPs[a0:a1] < v))[0]
        if len(u): j, d = a0 + u[0], 1
    if side in "LO":
        u = np.nonzero((Ls[a0:a1] <= v) & (CPs[a0:a1] > v))[0]
        if len(u) and (j < 0 or a0 + u[0] < j): j, d = a0 + u[0], -1
    return j, d


# ---------------------------------------------------------------- Q4b engine
def q4b_fill(Os, Hs, Ls, Cs, j, d, tf, f=0.5):
    """after a sweep (d = +1 up-sweep -> short), limit at f of the extreme candle's wick; returns (minute, entry, stop)"""
    lim = ext = st = None
    for mm in range(j, min(j + 31, EXIT)):
        if lim is not None and ((d == 1 and Hs[mm] >= lim) or (d == -1 and Ls[mm] <= lim)):
            return mm, lim, st
        if (mm + 1) % tf == 0:
            k0 = mm + 1 - tf
            if d == 1:
                ch = Hs[k0:mm + 1].max()
                if ext is None or ch > ext:
                    ext = ch; lim = ch - f * (ch - max(Os[k0], Cs[mm])); st = ch + 2 * TICK
            else:
                cl = Ls[k0:mm + 1].min()
                if ext is None or cl < ext:
                    ext = cl; lim = cl + f * (min(Os[k0], Cs[mm]) - cl); st = cl - 2 * TICK
    return None


def resolve(Hs, Ls, Cs, mf, side, e, st, T, opt):
    """side +1 long / -1 short; R units, gross. Fill minute: only the stop counts. Same-minute stop and target:
    conservative = stop, optimistic = target. Flat at 15:55."""
    R = abs(e - st); tg = e + side * T * R
    if (side == -1 and Hs[mf] >= st) or (side == 1 and Ls[mf] <= st): return -1.0
    hs, ls = Hs[mf + 1:EXIT], Ls[mf + 1:EXIT]
    if side == -1: sh, th = hs >= st, ls <= tg
    else: sh, th = ls <= st, hs >= tg
    i_s = np.argmax(sh) if sh.any() else 10 ** 9; i_t = np.argmax(th) if th.any() else 10 ** 9
    if i_s == 10 ** 9 and i_t == 10 ** 9: return side * (Cs[EXIT - 1] - e) / R
    if i_t < i_s or (i_t == i_s and opt): return float(T)
    return -1.0


# ---------------------------------------------------------------- one pass over the days
def run(D, E, tag, quick=False, parts=("q1", "q2", "q3", "q4a", "q4b", "q5"), seed=7):
    rng = np.random.default_rng(seed)
    O, H, L, C, CP = D["O"], D["H"], D["L"], D["C"], D["CP"]
    days = [s for s in range(2, len(C)) if D["valid"][s] and np.isfinite(D["atr"][s]) and D["per"][s] >= 0]
    if quick: days = days[::3]
    R = dict(q1=[], q3=[[] for _ in UNI], q4b={tf: [[] for _ in UNI] for tf in (1, 5)}, coin={1: [], 5: []}, q4a=[], q5=[],
             q2={(u, k, f, p): 0 for u in range(len(UNI)) for k in KS for f in FAM + ["ANY"] for p in range(4)},
             q2n=np.zeros(4), q3es=[])
    for n_, s in enumerate(days):
        p = D["per"][s]; atr = D["atr"][s]
        Os, Hs, Ls, Cs, CPs = O[s], H[s], L[s], C[s], CP[s]
        hm_ = R0 + int(np.argmax(Hs[R0:R1])); lm_ = R0 + int(np.argmin(Ls[R0:R1]))
        hod, lod = Hs[hm_], Ls[lm_]
        if "q1" in parts:
            R["q1"].append((p, hm_, lm_, int(np.argmax(Hs)), int(np.argmin(Ls))))
        if "q5" in parts:
            R["q5"].append((p,) + tuple(int(Hs[R0:R0 + w].max() >= hod) + int(Ls[R0:R0 + w].min() <= lod) for w in (30, 60, 90)))
        need_lv = any(q in parts for q in ("q2", "q3", "q4b"))
        if need_lv:
            lev = levels(D, s); U = universes(D, s, lev, rng)
        # ---- Q2: is the extreme a sweep of level X?
        if "q2" in parts:
            R["q2n"][p] += 1
            for u, LV in enumerate(U):
                hit = {(k, x): set() for k in KS for x in "HL"}
                for f, sd, v, a0, a1 in LV:
                    if sd in "HO" and v <= hod:
                        w0, w1 = max(hm_ - 30, a0), min(hm_ + 1, a1)
                        if w1 > w0 and ((Hs[w0:w1] >= v) & (CPs[w0:w1] < v)).any():
                            for k in KS:
                                if hod - v <= k * atr: hit[(k, "H")].add(f)
                    if sd in "LO" and v >= lod:
                        w0, w1 = max(lm_ - 30, a0), min(lm_ + 1, a1)
                        if w1 > w0 and ((Ls[w0:w1] <= v) & (CPs[w0:w1] > v)).any():
                            for k in KS:
                                if v - lod <= k * atr: hit[(k, "L")].add(f)
                for k in KS:
                    for x in "HL":
                        for f in hit[(k, x)]: R["q2"][(u, k, f, p)] += 1
                        if hit[(k, x)]: R["q2"][(u, k, "ANY", p)] += 1
        # ---- Q3 events
        if "q3" in parts or "q4b" in parts:
            es_s = E["idx"].get(D["d"][s]) if E is not None else None
            es_ev = None
            if es_s is not None and es_s >= 2 and "q3" in parts:
                es_ev = {}
                for f, sd, v, a0, a1 in levels(E, es_s):
                    j, d = first_cross(E["H"][es_s], E["L"][es_s], E["CP"][es_s], sd, v, a0, a1)
                    if j >= 0: es_ev.setdefault(f, []).append((d, j))
            for u, LV in enumerate(U):
                evs = []
                for f, sd, v, a0, a1 in LV:
                    j, d = first_cross(Hs, Ls, CPs, sd, v, a0, a1)
                    if W0 <= j < W1: evs.append((f, d, j, v))
                if "q3" in parts:
                    for f, d, j, v in evs:
                        B = j // 5
                        rec = any((Cs[5 * bb + 4] < v) if d == 1 else (Cs[5 * bb + 4] > v) for bb in range(B, B + 3))
                        wend = max(j, min(5 * (B + 3) - 1, W1 - 1))
                        if d == 1:
                            ext = Hs[j:wend + 1].max(); held = ext >= Hs[wend + 1:R1].max()
                            mfe, mae = (v - Ls[j:R1].min()) / atr, (Hs[j:R1].max() - v) / atr
                        else:
                            ext = Ls[j:wend + 1].min(); held = ext <= Ls[wend + 1:R1].min()
                            mfe, mae = (Hs[j:R1].max() - v) / atr, (v - Ls[j:R1].min()) / atr
                        hr = 0 if j < 930 else (1 if j < 960 else 2)
                        smt = np.nan
                        if u == 0 and es_ev is not None:
                            smt = float(not any(dd == d and abs(jj - j) <= 10 for dd, jj in es_ev.get(f, [])))
                        R["q3"][u].append((p, FAM.index(f), d, hr, int(rec), int(held), mfe, mae, smt))
                if "q4b" in parts:
                    for tf in (1, 5):
                        best = {}
                        for f, d, j, v in evs:
                            r = q4b_fill(Os, Hs, Ls, Cs, j, d, tf)
                            if r is not None and (d not in best or r[0] < best[d][0]): best[d] = r
                        for d, (mf, e, st) in best.items():
                            side = -d; Rp = abs(e - st)
                            row = [p, Rp] + [resolve(Hs, Ls, Cs, mf, side, e, st, T, o) - COST / Rp for T in TGT for o in (False, True)]
                            R["q4b"][tf][u].append(row)
                            if u == 0:
                                cs = side if rng.random() < 0.5 else -side; cst = e - cs * Rp
                                R["coin"][tf].append([p, Rp] + [resolve(Hs, Ls, Cs, mf, cs, e, cst, T, False) - COST / Rp for T in TGT])
        # ---- Q4a (hindsight)
        if "q4a" in parts:
            for x, m in (("L", lm_), ("H", hm_)):
                for tf in (1, 5):
                    k0 = (m // tf) * tf; k1 = k0 + tf
                    if x == "L": ext = lod; wick = min(Os[k0], Cs[k1 - 1]) - ext
                    else: ext = hod; wick = ext - max(Os[k0], Cs[k1 - 1])
                    for f in (0.5, 0.618, 0.79):
                        if x == "L": e = ext + f * wick; st = ext - 2 * TICK; hit = Ls[k1:EXIT] <= e
                        else: e = ext - f * wick; st = ext + 2 * TICK; hit = Hs[k1:EXIT] >= e
                        Rp = abs(e - st)
                        if k1 < EXIT and hit.any():
                            i = int(np.argmax(hit)); mf = k1 + i
                            if mf + 1 < EXIT:
                                fav = (Hs[mf + 1:EXIT].max() - e) if x == "L" else (e - Ls[mf + 1:EXIT].min()); mfe = fav / Rp
                            else: mfe = 0.0
                            R["q4a"].append((p, tf, f, 1, i + 1, Rp, mfe))
                        else:
                            R["q4a"].append((p, tf, f, 0, np.nan, Rp, np.nan))
        if n_ % 500 == 0: print(f"  [{tag}] {n_}/{len(days)} {D['d'][s].date()}", flush=True)
    R["ndays"] = len(days)
    return R


# ---------------------------------------------------------------- reports
def rep_q1(Rr, Rw):
    say("## Q1 — when are HOD and LOD made?")
    a, w = np.array(Rr["q1"]), np.array(Rw["q1"])
    say("Share of days (%) whose RTH high / low was first touched in each 15-minute bin. RW = random walk with the same "
        "U-shaped intraday volatility (same days).")
    say()
    for col, nm in ((1, "HOD"), (2, "LOD")):
        rows = []
        for b in range(26):
            lo, hi = R0 + 15 * b, R0 + 15 * (b + 1)
            hh = f"{(lo + 1080) // 60 % 24:02d}:{(lo + 1080) % 60:02d}"
            r = [hh]
            for p in range(4):
                x, y = a[a[:, 0] == p], w[w[:, 0] == p]
                r += [pc(((x[:, col] >= lo) & (x[:, col] < hi)).sum(), len(x)), pc(((y[:, col] >= lo) & (y[:, col] < hi)).sum(), len(y))]
            rows.append(r)
        say(f"**{nm}**"); table(["bin"] + [f"{q} {z}" for q in PN for z in ("real", "RW")], rows)
    rows = []
    for nm, cut in (("by 10:00", 960), ("by 10:30", 990), ("by 11:00", 1020), ("by 12:00", 1080), ("in the first 10 min", 940)):
        for wh in ("HOD", "LOD", "both", "either"):
            if nm == "in the first 10 min" and wh != "either": continue
            r = [nm, wh]
            for p in range(4):
                for z in (a, w):
                    x = z[z[:, 0] == p]; h_, l_ = x[:, 1] < cut, x[:, 2] < cut
                    v = {"HOD": h_, "LOD": l_, "both": h_ & l_, "either": h_ | l_}[wh]
                    r.append(pc(v.sum(), len(x)))
            rows.append(r)
    say("**Share of days (%) on which the extreme was already in place**")
    table(["when", "which"] + [f"{q} {z}" for q in PN for z in ("real", "RW")], rows)
    rows = []
    for hh in range(24):
        lo = ((hh - 18) % 24) * 60
        if lo >= N: continue
        r = [f"{hh:02d}:00"]
        for p in range(4):
            x, y = a[a[:, 0] == p], w[w[:, 0] == p]
            for z in (x, y): r.append(pc((((z[:, 3] >= lo) & (z[:, 3] < lo + 60)).sum() + ((z[:, 4] >= lo) & (z[:, 4] < lo + 60)).sum()) / 2, len(z)))
        rows.append(r)
    rows.sort(key=lambda r: (int(r[0][:2]) - 18) % 24)
    say("**Secondary: whole session 18:00-17:00 — % of days whose session high or low (average of the two) was made in each hour**")
    table(["hour"] + [f"{q} {z}" for q in PN for z in ("real", "RW")], rows)


def rep_q5(Rr, Rw):
    say("## Q5 — does the first-hour extreme hold?")
    say("% of day extremes (HOD and LOD pooled) already set in the first 30 / 60 / 90 minutes of RTH, i.e. never beaten to 16:00.")
    say()
    a, w = np.array(Rr["q5"]), np.array(Rw["q5"]); rows = []
    for i, nm in enumerate(("09:30-10:00", "09:30-10:30", "09:30-11:00")):
        r = [nm]
        for p in range(4):
            for z in (a, w):
                x = z[z[:, 0] == p]; r.append(pc(x[:, 1 + i].sum(), 2 * len(x)))
        rows.append(r)
    table(["window"] + [f"{q} {z}" for q in PN for z in ("real", "RW")], rows)


def q2_gap(R, k, f, p):
    n = 2 * R["q2n"][p]
    if not n: return np.nan, np.nan, np.nan
    re_ = R["q2"][(0, k, f, p)] / n; tw = np.mean([R["q2"][(u, k, f, p)] / n for u in (1, 2, 3, 4)])
    return re_, tw, R["q2"][(5, k, f, p)] / n


def rep_q2(R, Rw=None, title="Q2"):
    say(f"## {title} — at which level is the HOD / LOD made?")
    say("% of day extremes (HOD + LOD, 2 per day) that are a sweep of the level: crossed in the extreme's minute or the 30 "
        "minutes before, and the extreme at most k x ATR beyond it. Twins = the same level moved -0.5 / -0.25 / +0.25 / +0.5 ATR "
        "(mean of the four); random = a random price in yesterday's RTH range. **A special level must beat its twins.**")
    if Rw is not None:
        say("Levels that sit near the price (equal highs, the overnight range, the 09:30 open) beat their shifted twins even on "
            "a random walk, because the twins are further from the price. So the last column counts the periods where the "
            "real gap (real - twins) is larger than the same gap on the random walk. **That column is the verdict.**")
    say()
    verdict = {}
    for k in KS:
        rows = []
        for f in FAM + ["ANY"]:
            r = [FAM_HE[f]]; wins = 0
            for p in range(4):
                re_, tw, rd = q2_gap(R, k, f, p)
                r.append(f"{100 * re_:.1f} / {100 * tw:.1f} / {100 * rd:.1f}")
                if Rw is not None:
                    wr, wt, _ = q2_gap(Rw, k, f, p); r[-1] += f" (walk {100 * (wr - wt):+.1f})"
                    wins += (re_ - tw) > (wr - wt)
                else: wins += re_ > tw
            r.append(f"{wins}/4"); rows.append(r)
            if k == 0.10: verdict[f] = wins
        say(f"**k = {k:.2f} ATR** — cells: real / twins / random" + (" (walk: real - twins on the random walk)" if Rw is not None else ""))
        table(["level"] + PN + ["beats twins" + (" by more than the walk" if Rw is not None else "")], rows)
    return verdict


def q3_arr(R, u):
    return np.array(R["q3"][u], dtype=float) if R["q3"][u] else np.zeros((0, 9))


def rep_q3(R, title="Q3", Rw=None):
    say(f"## {title} — a sweep that reverses vs one that continues (real time, 08:30-11:00, first sweep of each level)")
    say("held = the furthest price made from the sweep to the end of the reclaim window (capped 11:00) was never beaten to "
        "16:00, i.e. it became the day's high / low. Cells: real held % (n) / twins held %. MFE / MAE from the level, in ATR, medians.")
    say()
    if Rw is not None:
        say("The last column counts the periods where real - twins is larger than the same gap on the random walk.")
        say()
    A = q3_arr(R, 0); T = [q3_arr(R, u) for u in (1, 2, 3, 4)]; Rd = q3_arr(R, 5)
    WA = q3_arr(Rw, 0) if Rw is not None else None; WT = [q3_arr(Rw, u) for u in (1, 2, 3, 4)] if Rw is not None else None
    verdict = {}

    def cell(mask_fn, p, A=A, T=T):
        x = A[(A[:, 0] == p) & mask_fn(A)]
        tw = [t[(t[:, 0] == p) & mask_fn(t)] for t in T]
        tv = [t[:, 5].mean() for t in tw if len(t)]
        return (x[:, 5].mean() if len(x) else np.nan), len(x), (np.mean(tv) if tv else np.nan)

    rows = []
    for fi, f in enumerate(FAM + ["ANY"]):
        mf = (lambda z: np.ones(len(z), bool)) if f == "ANY" else (lambda z, fi=fi: z[:, 1] == fi)
        r = [FAM_HE[f]]; wins = 0
        for p in range(4):
            a, n, t = cell(mf, p); r.append(f"{100 * a:.1f} ({n}) / {100 * t:.1f}" if n else "-")
            if WA is not None:
                wa, wn, wt = cell(mf, p, WA, WT)
                wins += bool(n) and bool(wn) and (a - t) > (wa - wt)
            else: wins += bool(n) and a > t
        x = A[mf(A)]; tt = np.concatenate([t[mf(t)] for t in T]) if T else x
        r += [f"{np.median(x[:, 6]):.2f} / {np.median(tt[:, 6]):.2f}" if len(x) and len(tt) else "-",
              f"{np.median(x[:, 7]):.2f} / {np.median(tt[:, 7]):.2f}" if len(x) and len(tt) else "-", f"{wins}/4"]
        rows.append(r); verdict[f] = wins
    table(["level"] + PN + ["MFE real / twins", "MAE real / twins", "beats twins" + (" by more than the walk" if WA is not None else "")], rows)
    rows = []
    for nm, fn in (("reclaim yes", lambda z: z[:, 4] == 1), ("reclaim no", lambda z: z[:, 4] == 0),
                   ("08:30-09:30", lambda z: z[:, 3] == 0), ("09:30-10:00", lambda z: z[:, 3] == 1), ("10:00-11:00", lambda z: z[:, 3] == 2)):
        r = [nm]
        for p in range(4):
            a, n, t = cell(fn, p); r.append(f"{100 * a:.1f} ({n}) / {100 * t:.1f}" if n else "-")
        rows.append(r)
    say("**Breakdown (all levels pooled)** — real held % (n) / twins held %")
    table(["group"] + PN, rows)
    if len(Rd):
        say(f"Random-level events: held {100 * Rd[:, 5].mean():.1f} % (n {len(Rd)}); real all levels {100 * A[:, 5].mean():.1f} % (n {len(A)}).")
        say()
    return verdict


def smt_test(A, rng, nperm=500):
    """held|SMT minus held|no SMT, per period, vs the same labels shuffled (a coin with the same frequency)"""
    rows, ps = [], []
    for p in range(4):
        x = A[(A[:, 0] == p) & np.isfinite(A[:, 8])]
        if len(x) < 20 or x[:, 8].sum() < 5 or (1 - x[:, 8]).sum() < 5:
            rows.append([PN[p], len(x), "-", "-", "-", "-", "-"]); ps.append(np.nan); continue
        s, h = x[:, 8] == 1, x[:, 5]
        diff = h[s].mean() - h[~s].mean()
        null = np.array([(lambda q: h[q].mean() - h[~q].mean())(rng.permutation(s)) for _ in range(nperm)])
        pv = (null >= diff).mean(); ps.append(pv)
        rows.append([PN[p], len(x), f"{100 * s.mean():.1f}", f"{100 * h[s].mean():.1f}", f"{100 * h[~s].mean():.1f}",
                     f"{100 * diff:+.1f} (coin {100 * np.percentile(null, 95):+.1f} at 95%)", f"{pv:.3f}"])
    table(["period", "events", "SMT %", "held with SMT", "held without", "difference", "p vs coin"], rows)
    return ps


def rep_q4a(R):
    say("## Q4a — entry at 50% of the extreme candle's wick (**HINDSIGHT: the HOD/LOD candle is known in advance. Upper bound, not tradable.**)")
    say("HOD and LOD pooled (2 per day). Stop 2 ticks beyond the extreme, so it can never be hit — the extreme is the day's. "
        "return = price came back to the entry after the candle closed (before 15:55). MFE in R to 15:55, from the fill.")
    say()
    a = np.array(R["q4a"], dtype=float); rows = []
    for tf in (1, 5):
        for f in (0.5, 0.618, 0.79):
            for p in range(4):
                x = a[(a[:, 0] == p) & (a[:, 1] == tf) & (a[:, 2] == f)]
                if not len(x): continue
                fl = x[x[:, 3] == 1]
                rr = [f"{tf}m", f, PN[p], pc(len(fl), len(x)), f"{np.median(fl[:, 4]):.0f}" if len(fl) else "-",
                      f"{np.median(x[:, 5]):.2f} ({np.percentile(x[:, 5], 25):.2f}-{np.percentile(x[:, 5], 75):.2f})"]
                rr += [pc((fl[:, 6] >= T).sum(), len(fl)) for T in (3, 5, 10, 15, 30)]
                rows.append(rr)
    table(["candle", "wick", "period", "return %", "min to return (med)", "R pts med (IQR)", ">=3R %", ">=5R %", ">=10R %", ">=15R %", ">=30R %"], rows)


def streak(v):
    m = c = 0
    for x in v:
        c = c + 1 if x < 0 else 0; m = max(m, c)
    return m


def rep_q4b(R, title="Q4b"):
    say(f"## {title} — the same entry in real time, on every Q3 event (max one trade per direction per day)")
    say(f"Net of costs ({COST:.2f} pts a trade = 0.5 tick a side + MNQ commission). cons = stop first when stop and target share a "
        "minute, opt = target first. Breakeven = the win rate that pays at that target after the average cost.")
    say()
    out = {}
    for tf in (1, 5):
        A = np.array(R["q4b"][tf][0], dtype=float) if R["q4b"][tf][0] else np.zeros((0, 2 + 2 * len(TGT)))
        tw = [np.array(R["q4b"][tf][u], dtype=float) for u in (1, 2, 3, 4) if R["q4b"][tf][u]]
        rd = np.array(R["q4b"][tf][5], dtype=float) if R["q4b"][tf][5] else None
        co = np.array(R["coin"][tf], dtype=float) if R["coin"][tf] else None
        rows = []
        for i, T in enumerate(TGT):
            c, o = 2 + 2 * i, 3 + 2 * i
            if not len(A): continue
            mc = (COST / A[:, 1]).mean()
            row = [f"{tf}m", f"{T}R", len(A), f"{100 * (A[:, c] > 0).mean():.1f} / {100 * (A[:, o] > 0).mean():.1f}",
                   f"{A[:, c].mean():+.3f} / {A[:, o].mean():+.3f}", f"{100 * (1 + mc) / (T + 1):.1f}", streak(A[:, c])]
            row += [f"{A[A[:, 0] == p, c].mean():+.3f}" if (A[:, 0] == p).any() else "-" for p in range(4)]
            row += [f"{np.mean([t[:, c].mean() for t in tw]):+.3f}" if tw else "-", f"{rd[:, c].mean():+.3f}" if rd is not None else "-",
                    f"{co[:, 2 + i].mean():+.3f}" if co is not None else "-"]
            rows.append(row); out[(tf, T)] = [A[A[:, 0] == p, c].mean() if (A[:, 0] == p).any() else np.nan for p in range(4)]
        table(["candle", "target", "trades", "win % cons / opt", "avg R cons / opt", "breakeven %", "longest losing run"]
              + [f"avg R {q}" for q in PN] + ["twins avg R", "random lv avg R", "coin side avg R"], rows)
        if len(A):
            say(f"{tf}m: R size in points median {np.median(A[:, 1]):.2f} (IQR {np.percentile(A[:, 1], 25):.2f}-{np.percentile(A[:, 1], 75):.2f}); "
                f"average cost {(COST / A[:, 1]).mean():.2f} R a trade.")
            say()
    return out


# ---------------------------------------------------------------- random walk (Q1 / Q5 baseline and the engine check)
def walk(D, E, seed, plant=False, rho=0.9):
    rng = np.random.default_rng(seed)
    def prof(X):
        r = np.diff(X["C"].ravel(), prepend=X["C"][0, 0]).reshape(X["C"].shape)
        sd = r.std(1); sd[sd <= 0] = np.nanmedian(sd[sd > 0]); v = X["valid"]
        return sd, np.sqrt(((r[v] / sd[v, None]) ** 2).mean(0))
    sdN, UN = prof(D)
    if E is not None:
        sdE, UE = prof(E); ratio = np.nanmedian([sdE[E["idx"][dd]] / sdN[s] for s, dd in enumerate(D["d"]) if dd in E["idx"]])
    nS = len(D["C"]); out = {k: np.zeros((nS, N)) for k in ("O", "H", "L", "C", "eO", "eH", "eL", "eC")}
    pn, pe = D["C"][0, 0], (E["C"][0, 0] if E is not None else 0.0)
    rng_hist = []
    for s in range(nS):
        z = rng.normal(size=(N, 4))
        x = pn + np.cumsum((z * (sdN[s] * UN / 2)[:, None]).ravel()).reshape(N, 4)
        o = np.r_[pn, x[:-1, 3]]; h = np.maximum(x.max(1), o); l = np.minimum(x.min(1), o); c = x[:, 3].copy()
        if plant and s >= 15 and len(rng_hist) >= 14:
            pdh = out["H"][s - 1, R0:R1].max(); atr = np.mean(rng_hist[-14:])
            cp = np.r_[pn, c[:-1]]; jj = np.nonzero((h[W0:W1] >= pdh) & (cp[W0:W1] < pdh))[0]
            if len(jj):
                j = W0 + jj[0]; sh = np.zeros(N); m = np.arange(j + 1, N); sh[j + 1:] = np.minimum((m - j) / 60, 1) * 0.5 * atr
                o, h, l, c = o - sh, h - sh, l - sh, c - sh
        out["O"][s], out["H"][s], out["L"][s], out["C"][s] = o, h, l, c; pn = c[-1]
        if D["valid"][s]: rng_hist.append(h[R0:R1].max() - l[R0:R1].min())
        if E is not None:
            z2 = rho * z + math.sqrt(1 - rho * rho) * rng.normal(size=(N, 4))
            y = pe + np.cumsum((z2 * (sdN[s] * ratio * UE / 2)[:, None]).ravel()).reshape(N, 4)
            eo = np.r_[pe, y[:-1, 3]]
            out["eO"][s], out["eH"][s], out["eL"][s], out["eC"][s] = eo, np.maximum(y.max(1), eo), np.minimum(y.min(1), eo), y[:, 3]; pe = y[-1, 3]
    W = derive(dict(d=D["d"], O=out["O"], H=out["H"], L=out["L"], C=out["C"], valid=D["valid"].copy(), mk=D["mk"]))
    WE = derive(dict(d=D["d"], O=out["eO"], H=out["eH"], L=out["eL"], C=out["eC"], valid=D["valid"].copy(), mk="ES")) if E is not None else None
    return W, WE


# ---------------------------------------------------------------- causality check
def causality(D, n=300, seed=11):
    """levels rebuilt from data cut at a minute t (everything later = NaN) must equal the full build for every level
    already available at t"""
    rng = np.random.default_rng(seed)
    days = [s for s in range(3, len(D["C"])) if D["valid"][s] and np.isfinite(D["atr"][s])]
    ok = bad = 0
    for s in rng.choice(days, min(n, len(days)), replace=False):
        t = int(rng.integers(0, N))
        full = sorted((f, sd, round(v, 4), a0, a1) for f, sd, v, a0, a1 in levels(D, s) if a0 <= t)
        Hc, Lc, Oc = D["H"][:s + 1].copy(), D["L"][:s + 1].copy(), D["O"][:s + 1].copy()
        for X in (Hc, Lc, Oc): X[s, t + 1:] = np.nan
        cut = sorted((f, sd, round(v, 4), a0, a1) for f, sd, v, a0, a1 in levels(D, s, Hc, Lc, Oc) if a0 <= t)
        if full == cut: ok += 1
        else: bad += 1
    return ok, bad


# ---------------------------------------------------------------- Hebrew summary (rule-based from the numbers above)
def summary(v2, v3, ps, q4, q1r, q1w, wv2, pv3):
    L = []
    real2 = [FAM_HE[f] for f in FAM if v2.get(f) == 4]
    L.append("Q2: רמות שמנצחות את התאומים המוזזים בכל 4 התקופות, יותר מאשר בהילוך מקרי (k 0.10): " + (", ".join(real2) if real2 else "אף אחת") + ".")
    L.append("Q2: שאר הרמות לא עקביות מול התאומים, כלומר רעש. שים לב: מתוך 11 רמות, כ-0.7 יעברו 4/4 גם במקרה (1/16 לכל רמה), אז רמה בודדת שעברה עדיין צריכה אישור.")
    real3 = [FAM_HE[f] for f in FAM if v3.get(f) == 4]
    L.append("Q3: סוויפ שהפך ל-HOD/LOD יותר מהתאום שלו בכל התקופות, יותר מאשר בהילוך מקרי: " + (", ".join(real3) if real3 else "אף רמה") + ".")
    sp = [p for p in ps if np.isfinite(p)]
    L.append(f"Q3 SMT: p מול מטבע לפי תקופה: {', '.join(f'{p:.2f}' for p in ps)}. " +
             ("SMT מעלה את הסיכוי בכל התקופות." if sp and len(sp) == 4 and max(sp) < 0.05 else "לא עקבי מול המטבע, כלומר רעש."))
    a, w = np.array(q1r), np.array(q1w)
    fr, fw = ((a[:, 1] < 960) | (a[:, 2] < 960)).mean(), ((w[:, 1] < 960) | (w[:, 2] < 960)).mean()
    L.append(f"Q1: לפחות קצה אחד נוצר עד 10:00 ב-{100 * fr:.0f}% מהימים, מול {100 * fw:.0f}% בהילוך מקרי. רוב הצורה של השעות היא סטטיסטיקה של הילוך מקרי, וההפרש הוא מה שאמיתי.")
    L.append("Q4a: הכניסה ב-50% של הפתילה בנר ה-HOD/LOD היא hindsight בלבד, כי אף אחד לא יודע בזמן אמת איזה נר הוא הקצה. זה גבול עליון.")
    for (tf, T), vals in sorted(q4.items()):
        if T in (3, 10):
            pos = sum(1 for x in vals if np.isfinite(x) and x > 0)
            L.append(f"Q4b {tf}m יעד {T}R: ממוצע R נטו לפי תקופה {', '.join(f'{x:+.2f}' for x in vals)}, חיובי ב-{pos}/4 תקופות.")
    L.append(f"בדיקת מנוע: בהילוך מקרי {sum(1 for f, x in wv2.items() if x == 4 and f != 'ANY')} רמות 'ניצחו' תאומים ב-4/4 בלי תיקון (לכן הפסיקה מתקנת לפי ההילוך). "
             f"עם דפוס שתול, PDH/PDL ניצח ב-{pv3.get('PD', 0)}/4 (מצופה 4).")
    return L[:15]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--quick", action="store_true")
    ap.add_argument("--out", default=os.path.join(H_, "RESULTS.md")); a = ap.parse_args()
    print("loading NQ / ES ...", flush=True)
    D = load("NQ")
    try: E = load("ES")
    except FileNotFoundError: E = None; print("  no ES file: SMT skipped", flush=True)
    vd = int(D["valid"].sum())
    say("# HOD / LOD — measurement only (stage 1)")
    say(f"Spec: PROMPT.md. Data: Databento NQ{' + ES' if E is not None else ''} 1-minute, {D['d'][0].date()} to {D['d'][-1].date()}, "
        f"{vd} full days (short days dropped){' — QUICK RUN, every 3rd day' if a.quick else ''}. Nothing here is optimised.")
    say()
    ok, bad = causality(D)
    say(f"**Causality check:** levels rebuilt from data cut at a random minute = the full build on {ok} of {ok + bad} samples.")
    say()
    print("random walk ...", flush=True)
    W, WE = walk(D, E, seed=3)
    Rr = run(D, E, "real", a.quick)
    Rw = run(W, WE, "walk", a.quick)
    rep_q1(Rr, Rw)
    v2 = rep_q2(Rr, Rw)
    v3 = rep_q3(Rr, Rw=Rw)
    ps = [np.nan] * 4
    if E is not None:
        say("### SMT — NQ swept, ES did not (same level type, +-10 min) vs a coin with the same frequency")
        ps = smt_test(q3_arr(Rr, 0), np.random.default_rng(5))
        say("### Reverse SMT — ES swept, NQ did not (ES as the primary market)")
        Re = run(E, D, "es", a.quick, parts=("q3",))
        smt_test(q3_arr(Re, 0), np.random.default_rng(6))
    rep_q4a(Rr)
    q4 = rep_q4b(Rr)
    rep_q5(Rr, Rw)
    say("# Engine check")
    say("## A. Random walk (no structure): real levels should equal their twins, trades should lose about the cost")
    wv2 = rep_q2(Rw, title="Q2 on the walk")
    wv3 = rep_q3(Rw, "Q3 on the walk")
    rep_q4b(Rw, "Q4b on the walk")
    print("planted walk ...", flush=True)
    P, PE = walk(D, E, seed=4, plant=True)
    Rp = run(P, PE, "plant", a.quick, parts=("q3", "q4b"))
    say("## B. Walk with a planted pattern (after the first PDH sweep 08:30-11:00 the price drifts down 0.5 ATR in 60 min): PD should stand out")
    pv3 = rep_q3(Rp, "Q3 on the planted walk", Rw=Rw)
    rep_q4b(Rp, "Q4b on the planted walk")
    say("# סיכום (נוצר אוטומטית מהמספרים, בלי פרשנות)")
    for x in summary(v2, v3, ps, q4, Rr["q1"], Rw["q1"], wv2, pv3): say("- " + x)
    with open(a.out, "w", encoding="utf-8") as fh: fh.write("\n".join(OUT) + "\n")
    print(f"\nwritten {a.out}", flush=True)


if __name__ == "__main__":
    main()
