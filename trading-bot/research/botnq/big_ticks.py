"""The closest combination of big_search.py on real MNQ ticks (Dec 2025 - Dec 2026), $1.34 a round trip per MNQ.
    python botnq/big_ticks.py 0..3 (one tick file each), then: python botnq/big_ticks.py sum -> botnq/big_ticks.md"""
import os, sys, glob, pickle, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); TMP = os.environ["BT_TMP"]; TD = os.path.join(os.path.expanduser(os.environ.get("EDGE_DATA", "~/edge-data")), "ticks")
import big_search as BS
r0 = pd.read_csv(os.path.join(H, "big_best.csv")).iloc[0]
def lists():
    out = []
    for bot, li in ((1, int(r0.l1)), (2, int(r0.l2))):
        q = pickle.load(open(os.path.join(TMP, f"big_{li}.pkl"), "rb")); M = np.unpackbits(q["M"], axis=1)[:, :q["V"].shape[1]].astype(bool); out.append((bot, BS.LISTS[li], q["S"], M[int(r0.m_old)], M[int(r0.m_new)], q["V"][int(r0.e_old)], q["V"][int(r0.e_new)]))
    return out
def play(x, e, rg):
    """points per first unit, units used"""
    i, j, k = BS.EXN[e]; v = lambda q: q[1] * rg if q[0] == "r" else q[1]; tp, sl, mg = v(BS.TPS[i]), v(BS.SLS[j]), BS.MG[k]; F = lambda c: int(c.argmax()) if c.any() else 10**9
    a, b = F(x >= tp + .25), F(x <= -sl); end = float(x[-1]); base = tp if a < b else float(x[b]) if b < 10**9 else end
    if mg.startswith("stop to"):
        o, t = float(mg.split("+")[1].split()[0]), float(mg.split("+")[2]); z = F(x >= t)
        if z < 10**9: w = F(x[z + 1:] <= o); w = z + 1 + w if w < 10**9 else w; return (float(x[w]), 1) if w < min(a, b) else (base, 1)
    if mg.startswith("double"):
        X = float(mg.split("-")[1]); z = F(x <= -X)
        if z < min(a, b): s = float(x[z]); w = F(x[z + 1:] >= (2 * s) / 3 + tp + .25); w = z + 1 + w if w < 10**9 else w; return (3 * tp, 3) if w < b else (float(x[b]) * 3 - 2 * s if b < 10**9 else 3 * end - 2 * s, 3)
    assert not mg.startswith("out after"), "time exit needs times"; return base, 1
if sys.argv[1] != "sum":
    z = np.load(sorted(glob.glob(os.path.join(TD, "MNQ *.Last.npz")))[int(sys.argv[1])]); t, p = z["t"], z["p"].astype(np.float32); R = []; at = lambda d, m: np.searchsorted(t, (d + pd.Timedelta(minutes=m)).tz_localize("America/New_York").tz_convert("UTC").value)
    for bot, (_, a, b, u), S, m1, m2, v1, v2 in lists():
        for g in range(len(S)):
            d, s = BS.DAYS[int(S[g, 0])], S[g, 1]
            if d.value < t[0] - 864e11 or d.value > t[-1]: continue
            e = at(d, 960); vol = e - at(d, 0)
            if vol < 20000: continue
            i, j, k = at(d, a), at(d, b), at(d, u)
            if j - i < 100 or k - j < 100: continue
            w = p[j:k]; hi, lo = float(p[i:j].max()), float(p[i:j].min()); hit = w >= hi if s > 0 else w <= lo
            if not hit.any(): continue
            n = j + int(hit.argmax()); x = (p[n:e] - p[n]) * s; x = x[np.r_[True, x[1:] != x[:-1]]]; o, _ = play(x, int(r0.e_old), hi - lo); q, un = play(x, int(r0.e_new), hi - lo); R.append((d, vol, bot, s, m1[g], m2[g], o, q, un, v1[g], v2[g], hi - lo))
    pd.DataFrame(R, columns="d vol bot s m1 m2 old new units b_old b_new rg".split()).to_csv(os.path.join(TMP, f"bigt{sys.argv[1]}.csv"), index=False); sys.exit()
R = pd.concat([pd.read_csv(os.path.join(TMP, f"bigt{i}.csv")) for i in range(4)]); R = R[R.vol == R.groupby("d").vol.transform("max")]; OUT = []
def say(s=""): print(s); OUT.append(s)
say(f"closest combination on ticks, {R.d.min()[:10]} -> {R.d.max()[:10]} | {r0.b1} {r0.b2}")
for nm, m, c, bc, un, ex, fl in (("OLD", "m1", "old", "b_old", None, r0.old_exit, r0.old_filter), ("NEW", "m2", "new", "b_new", "units", r0.new_exit, r0.new_filter)):
    q = R[R[m]]; x = q[c].values; fee = 1.34 * (q[un].values if un else 1); net = 2 * x - fee; bn = 2 * q[bc].values; L = x[x < -5]
    say(f"{nm} {ex} | {fl}: {len(q)} trades; ticks: profit after fee in {np.mean(net > 0):.1%}, above entry {np.mean(x > 0):.1%}, real losers (worse than -5 pts) {len(L)}, average {net.mean() / 2:+.2f} pts = ${net.mean():+.2f} (+-{1.96 * net.std() / len(net)**.5:.2f}), total ${net.sum():+,.0f}, average big loser {-L.mean() if len(L) else 0:.0f} pts, worst {x.min():.0f}, average win after fee {net[net > 0].mean() / 2:.2f} pts, median target {.01 * q.rg.median():.2f} | same trades on bars: above entry {np.mean(bn > 0):.1%}, ${bn.mean() - 1.34:+.2f} (one-unit fee)")
if "sum" in sys.argv:
    for nm, k in (("OLD", 3), ("NEW", 4)):
        v = np.concatenate([q[5 if k == 3 else 6][q[k]] for q in lists()]); say(f"{nm} on 38 months of bars, before fees: {len(v)} trades, {(v <= 0).sum()} losers, {np.mean(v > 0):.2%}, {v.mean():+.2f} pts a trade; closing at +0.5: {np.mean(v == .5):.0%}")
open(os.path.join(H, "big_ticks.md"), "w").write("\n".join(OUT) + "\n")
