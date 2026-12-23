"""Touch entries on real MNQ ticks (Dec 2025 - Dec 2026): targets 3-5, stops 40-95 / 300 / part of the range, and break-even with an offset.
    python botnq/stop_ticks.py 0..3 , then: python botnq/stop_ticks.py sum -> botnq/stop_ticks.md"""
import os, sys, glob, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); TD = os.path.join(os.path.expanduser(os.environ.get("EDGE_DATA", "~/edge-data")), "ticks"); TMP = os.environ["BT_TMP"]
files = sorted(glob.glob(os.path.join(TD, "MNQ *.Last.npz"))); TP = (3, 4, 5); SL = (40, 50, 60, 70, 80, 95, 300, .3, .4); BE = [(x, o) for x in (1, 2, 3) for o in (0, 1, 2)]
if sys.argv[1] != "sum":
    z = np.load(files[int(sys.argv[1])]); t = z["t"]; p = z["p"].astype(np.float32); rows = []; at = lambda d, m: np.searchsorted(t, (d + pd.Timedelta(minutes=m)).tz_localize("America/New_York").tz_convert("UTC").value)
    d0, d1 = (pd.Timestamp(int(x), tz="UTC").tz_convert("America/New_York").tz_localize(None).normalize() for x in (t[0], t[-1])); K = lambda m: int(m.argmax()) if m.any() else 10**9
    for d in pd.bdate_range(d0, d1):
        e = at(d, 960); vol = e - at(d, 0)
        if vol < 20000: continue
        for bot, a, b, u in ((1, 0, 360, 600), (2, 540, 605, 780)):
            i, j, k = at(d, a), at(d, b), at(d, u)
            if j - i < 100 or k - j < 100: continue
            hi, lo = float(p[i:j].max()), float(p[i:j].min()); w = p[j:k]
            for s, hit in ((1, w >= hi), (-1, w <= lo)):
                if not hit.any(): continue
                m = j + int(hit.argmax()); px = float(p[m]); q = px / 27000; x = (p[m:e] - px) * s; done = min(K(x <= -300 * q), K(x >= round(5 * q * 4) / 4 + .25)); last = float(x[-1]); x = x[:done + 1] if done < 10**9 else x; r = dict(d=d, vol=vol, bot=bot, s=s)
                for tp0 in TP:
                    tp = round(tp0 * q * 4) / 4; a_ = K(x >= tp + .25)
                    for sl0 in SL: sl = sl0 * q if sl0 >= 1 else sl0 * (hi - lo); b_ = K(x <= -sl); r[f"{tp0}/{sl0}"] = tp if a_ < b_ else float(x[b_]) if b_ < 10**9 else last
                tp = round(4 * q * 4) / 4; a_ = K(x >= tp + .25)
                for sl0 in (60, 95, 300):
                    b_ = K(x <= -sl0 * q)
                    for v, o in BE: A = K(x >= v * q); B = A + 1 + K(x[A+1:] <= o * .25) if A < 10**9 else 10**9; r[f"be{v}+{o}/{sl0}"] = tp if a_ < min(b_, B) else float(x[B]) if B < min(b_, 10**9) else float(x[b_]) if b_ < 10**9 else last
                rows.append(r)
    pd.DataFrame(rows).to_csv(os.path.join(TMP, f"st_part{sys.argv[1]}.csv"), index=False); sys.exit()
R = pd.concat([pd.read_csv(os.path.join(TMP, f"st_part{i}.csv"), parse_dates=["d"]) for i in range(len(files))]); R = R[R.vol == R.groupby("d").vol.transform("max")]; OUT = []
T = pd.read_csv(os.path.join(TMP, "touch_T.csv"), parse_dates=["d"]); R = R.merge(T[["d", "bot", "s", "mss1h"]], on=["d", "bot", "s"], how="left"); h1 = R.mss1h.fillna(False).astype(bool)
def say(s=""): print(s); OUT.append(s)
say(f"REAL TICKS, touch entry | {R.d.min().date()} -> {R.d.max().date()} | {len(R)} trades, {h1.sum()} with 1H structure | points per trade before cost; cost = 0.67 pt a trade ($1.34 round trip per MNQ)")
def row(c, lab):
    o = [f"   {lab:26s}"]
    for w in (h1 | True, h1): x = R[c][w].values; o.append(f"win {np.mean(x>0):6.1%}, at 0 {np.sum(x==0):3d}, below 0 {np.sum(x<0):3d}, not positive after cost {np.sum(x<=.67):3d}, avg {x.mean():+5.2f}, after cost {x.sum()-.67*len(x):+6.0f} pts")
    say(" | ".join(o))
say("\n## target / stop (all | 1H structure)")
for tp in TP:
    for sl in SL: row(f"{tp}/{sl}", f"+{tp} / stop " + (f"{sl}" if sl >= 1 else f"{sl:.0%} of range"))
say("\n## +4 with break-even (trigger points, offset ticks)")
for sl in (60, 95, 300):
    for v, o in BE: row(f"be{v}+{o}/{sl}", f"stop {sl}, after +{v} to +{o}t")
open(os.path.join(H, "stop_ticks.md"), "w").write("\n".join(OUT) + "\n")
