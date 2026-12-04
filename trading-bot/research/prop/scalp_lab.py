"""Scalp lab - NQ 1-minute, RTH, one trade per family per day, R units (R = result / stop distance, cost included).
Families (all momentum / reclaim scalps; the old 25 families were mostly fades at fixed levels):
  F1 drive_pb   opening drive 09:30-09:40 bigger than D x its 20-day median -> first pullback of P x drive (until 11:00)
                -> enter with the drive; stop 0.5 x drive; time stop 30 min
  F2 orb        first close outside the first N-min range (until 11:00) -> enter the break; stop S x range; time stop 30
  F3 ignition   a 1-min bar with range > M x yesterday's mean 1-min range, closing in its outer 20% (09:35-15:00)
                -> follow; stop = bar range x S; time stop 15 min
  F4 vwap_rcl   price below (above) the RTH VWAP for >= X minutes, then 2 closes back above (below), 10:00-15:00
                -> enter the reclaim; stop = 10-bar extreme +1 pt (>= 5 pts); time stop 30 min
  F5 sweep      price runs >= 2 pts past yesterday's RTH high (low) then closes back inside within 5 bars -> fade;
                stop = sweep extreme +1 pt; window to 12:00 or 16:00; time stop 30 min
Targets tp = 0.5 / 1 / 2 R. Cost 0.5 pt per trade (and 1.0 as a stress). Stop is checked before target inside a bar.
Edge = R of the signal side minus the average of BOTH sides at the same entry (what a coin would get there).
Choose on 2023-24 (t >= 1.5), judge on 2025-26, check 2019-22. Persistence of IS-positive variants (noise = 50%).
    python prop\\scalp_lab.py     (~10-25 min)  -> prop\\scalp_lab_results.txt
"""
import os, sys, itertools, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr")); sys.path.insert(0, H)
J = lambda hh, mm: (hh * 60 + mm - 18 * 60) % 1440
R0, R10, R11, R12, R15, R16 = J(9, 30), J(9, 40), J(11, 0), J(12, 0), J(15, 0), J(16, 0)
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)


def sim(s, k, side, sl, tp, tmax, cost):
    """enter at close of bar k; -> R after cost"""
    h, l, c = s["h"], s["l"], s["c"]; e = c[k]; end = min(k + 1 + tmax, R16)
    for m in range(k + 1, end):
        if (e - l[m] if side == 1 else h[m] - e) >= sl: return (-sl - cost) / sl
        if (h[m] - e if side == 1 else e - l[m]) >= tp: return (tp - cost) / sl
    return ((c[end - 1] - e) * side - cost) / sl


def both(s, k, side, sl, tpR, tmax, cost):
    a = sim(s, k, side, sl, tpR * sl, tmax, cost); b = sim(s, k, -side, sl, tpR * sl, tmax, cost); return a, (a + b) / 2


def f1(S, i, P, ctx):
    s = S[i]; o, h, l, c = s["o"], s["h"], s["l"], s["c"]; mv = c[R10 - 1] - o[R0]
    if abs(mv) < P["D"] * ctx["drive_med"][i] or ctx["drive_med"][i] <= 0: return None
    sd = int(np.sign(mv)); ext = h[R0:R10].max() if sd == 1 else l[R0:R10].min()
    for k in range(R10, R11):
        ext = max(ext, h[k]) if sd == 1 else min(ext, l[k])
        if (ext - c[k] if sd == 1 else c[k] - ext) >= P["P"] * abs(mv): return k, sd, max(0.5 * abs(mv), 3.0), 30
    return None


def f2(S, i, P, ctx):
    s = S[i]; h, l, c = s["h"], s["l"], s["c"]; a = R0 + P["N"]; hi, lo = h[R0:a].max(), l[R0:a].min(); rg = hi - lo
    if rg <= 0: return None
    for k in range(a, R11):
        if c[k] > hi: return k, 1, max(P["S"] * rg, 3.0), 30
        if c[k] < lo: return k, -1, max(P["S"] * rg, 3.0), 30
    return None


def f3(S, i, P, ctx):
    s = S[i]; h, l, c = s["h"], s["l"], s["c"]; m1 = ctx["m1"][i]
    if m1 <= 0: return None
    for k in range(J(9, 35), R15):
        r = h[k] - l[k]
        if r > P["M"] * m1:
            pos = (c[k] - l[k]) / r
            if pos >= 0.8: return k, 1, max(P["S"] * r, 3.0), 15
            if pos <= 0.2: return k, -1, max(P["S"] * r, 3.0), 15
    return None


def f4(S, i, P, ctx):
    s = S[i]; h, l, c, v = s["h"], s["l"], s["c"], s["v"]; tp = (h + l + c) / 3
    cv = np.cumsum(v[R0:R16]); cpv = np.cumsum((tp * v)[R0:R16]); vw = np.where(cv > 0, cpv / np.maximum(cv, 1e-9), np.cumsum(tp[R0:R16]) / np.arange(1, R16 - R0 + 1))
    below = above = 0
    for k in range(R0 + 1, R15):
        w = vw[k - R0]
        if c[k] < w: below += 1; above = 0 if c[k - 1] < vw[k - 1 - R0] else above
        else: above += 1
        if k < J(10, 0): continue
        if c[k] > w and c[k - 1] > vw[k - 1 - R0] and c[k - 2] < vw[k - 2 - R0] and below >= P["X"]:
            return k, 1, max(c[k] - l[k - 10:k + 1].min() + 1, 5.0), 30
        if c[k] < w and c[k - 1] < vw[k - 1 - R0] and c[k - 2] > vw[k - 2 - R0] and above >= P["X"]:
            return k, -1, max(h[k - 10:k + 1].max() - c[k] + 1, 5.0), 30
        if c[k] > w: below = 0 if c[k - 1] > vw[k - 1 - R0] and c[k - 2] > vw[k - 2 - R0] else below
    return None


def f5(S, i, P, ctx):
    s, p = S[i], S[i - 1]; h, l, c = s["h"], s["l"], s["c"]; ph, pl = p["h"][R0:R16].max(), p["l"][R0:R16].min()
    end = R12 if P["W"] == "12:00" else R16 - 30
    for k in range(R0, end):
        if h[k] >= ph + 2:
            for m in range(k, min(k + 5, end)):
                if c[m] < ph: return m, -1, max(h[k:m + 1].max() - c[m] + 1, 3.0), 30
            return None
        if l[k] <= pl - 2:
            for m in range(k, min(k + 5, end)):
                if c[m] > pl: return m, 1, max(c[m] - l[k:m + 1].min() + 1, 3.0), 30
            return None
    return None


FAM = {"F1 drive_pb": (f1, dict(D=(1.0, 1.5), P=(0.3, 0.5))), "F2 orb": (f2, dict(N=(5, 15), S=(0.5, 1.0))),
       "F3 ignition": (f3, dict(M=(3, 4), S=(0.5, 1.0))), "F4 vwap_rcl": (f4, dict(X=(15, 30, 60))),
       "F5 sweep": (f5, dict(W=("12:00", "16:00")))}
TPR = (0.5, 1.0, 2.0)


if __name__ == "__main__":
    from dfr_zones import load
    S = load(); N = len(S); yr = np.array([s["d"].year for s in S])
    drive = np.array([abs(s["c"][R10 - 1] - s["o"][R0]) for s in S]); m1 = np.array([np.mean(s["h"][R0:R16] - s["l"][R0:R16]) for s in S])
    ctx = dict(drive_med=np.r_[np.zeros(20), [np.median(drive[i - 20:i]) for i in range(20, N)]], m1=np.r_[0.0, m1[:-1]])
    PER = {"2023-24": (2023, 2024), "2025-26": (2025, 2026), "2019-22": (2019, 2022)}
    say(f"Scalp lab - NQ 1-min RTH. Days: {N}. Cost 0.5 pt (stress 1.0). Edge = signal side R - both-sides average R.")
    rows = []
    for fam, (fn, grid) in FAM.items():
        for vals in itertools.product(*grid.values()):
            P = dict(zip(grid, vals)); ev = {}
            for i in range(21, N):
                if yr[i] < 2019: continue
                x = fn(S, i, P, ctx)
                if x: ev[i] = x
            for tpR in TPR:
                res = {}
                for per, (y0, y1) in PER.items():
                    for cost in (0.5, 1.0):
                        r = [both(S[i], k, sd, sl, tpR, tm, cost) for i, (k, sd, sl, tm) in ev.items() if y0 <= yr[i] <= y1]
                        if len(r) < 20: res[(per, cost)] = None; continue
                        a = np.array([x[0] for x in r]); b = np.array([x[1] for x in r]); e = a - b
                        res[(per, cost)] = dict(n=len(a), R=a.mean(), win=np.mean(a > 0), edge=e.mean(), t=e.mean() / (e.std(ddof=1) / np.sqrt(len(e)) + 1e-12))
                name = f"{fam} " + " ".join(f"{k}{v}" for k, v in P.items()) + f" tp{tpR}R"
                rows.append((name, res))
    say(f"\n{len(rows)} variants. Columns: n / win / avg R / edge vs coin (t) per period, cost 0.5 pt.")
    say(f"{'variant':44} | {'2023-24 (choose)':^34} | {'2025-26 (judge)':^34} | {'2019-22 (check)':^26}")
    def cell(r): return f"{r['n']:4d} {r['win']:4.0%} {r['R']:+.3f} {r['edge']:+.3f} ({r['t']:+4.1f})" if r else f"{'-':>27}"
    for name, res in rows:
        a, b, c = res[("2023-24", 0.5)], res[("2025-26", 0.5)], res[("2019-22", 0.5)]
        say(f"{name:44} | {cell(a):34} | {cell(b):34} | {cell(c)[:26]:26}")
    pos = [(n, r) for n, r in rows if r[("2023-24", 0.5)] and r[("2023-24", 0.5)]["edge"] > 0]
    stay = [(n, r) for n, r in pos if r[("2025-26", 0.5)] and r[("2025-26", 0.5)]["edge"] > 0]
    say(f"\nPersistence: {len(pos)} variants with edge > 0 on 2023-24; {len(stay)} keep it on 2025-26 ({len(stay) / max(len(pos), 1):.0%}; noise = 50%).")
    pick = [(n, r) for n, r in rows if r[("2023-24", 0.5)] and r[("2023-24", 0.5)]["t"] >= 1.5]
    say(f"Chosen on 2023-24 (edge t >= 1.5): {len(pick)}")
    for n, r in sorted(pick, key=lambda x: -x[1][("2023-24", 0.5)]["t"]):
        b, c, b2 = r[("2025-26", 0.5)], r[("2019-22", 0.5)], r[("2025-26", 1.0)]
        ok = b and b["edge"] > 0 and b["t"] >= 2 and c and c["edge"] > 0 and b2 and b2["R"] > 0
        say(f"   {n:44} 2025-26 edge {b['edge'] if b else float('nan'):+.3f} t {b['t'] if b else float('nan'):+4.1f} | 2019-22 edge {c['edge'] if c else float('nan'):+.3f} | "
            f"cost 1.0 avg R {b2['R'] if b2 else float('nan'):+.3f}  {'PASSES' if ok else ''}")
    say("\nPASSES = edge > 0 with t >= 2 on 2025-26, edge > 0 on 2019-22, and still profitable at 1 pt cost. Anything else is noise.")
    open(os.path.join(H, "scalp_lab_results.txt"), "w").write("\n".join(OUT) + "\n")
