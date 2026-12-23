"""Does 'move the stop to entry after +1 point' survive real ticks? The range bots on MNQ trades (15 Dec 2025 - 11 Dec 2026).
Levels, entries (first trade beyond the level, filled there) and exits all from ticks. +4 / stop 300 (scaled to NQ 27,000); the target needs
a trade one tick through it; break-even stop = market order, filled at the trade that touches the entry price.
    python botnq/be_ticks.py <part 0-3>   then   python botnq/be_ticks.py sum  -> botnq/be_ticks.md"""
import os, sys, glob, io, contextlib, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); TD = os.path.join(os.path.expanduser(os.environ.get("EDGE_DATA", "~/edge-data")), "ticks"); TMP = os.environ.get("BT_TMP", TD)
files = sorted(glob.glob(os.path.join(TD, "MNQ *.Last.npz"))); XS = (1, 2, 3)
if sys.argv[1] != "sum":
    f = files[int(sys.argv[1])]; z = np.load(f); t = z["t"]; p = z["p"].astype(np.float32); rows = []; at = lambda d, m: np.searchsorted(t, (d + pd.Timedelta(minutes=m)).tz_localize("America/New_York").tz_convert("UTC").value)
    d0 = pd.Timestamp(int(t[0]), tz="UTC").tz_convert("America/New_York").tz_localize(None).normalize(); d1 = pd.Timestamp(int(t[-1]), tz="UTC").tz_convert("America/New_York").tz_localize(None).normalize()
    for d in pd.bdate_range(d0, d1):
        e = at(d, 960); vol = e - at(d, 0)
        if vol < 20000: continue
        for bot, a, b, u in ((1, 0, 360, 600), (2, 540, 605, 780)):
            i, j, k = at(d, a), at(d, b), at(d, u)
            if j - i < 100 or k - j < 100: continue
            hi, lo = p[i:j].max(), p[i:j].min(); w = p[j:k]
            for s, hit in ((1, w > hi), (-1, w < lo)):
                if not hit.any(): continue
                n = j + int(hit.argmax()); px = float(p[n]); x = (p[n:e] - px) * s; q = px / 27000; K = lambda m: int(m.argmax()) if m.any() else 10**9
                tp = round(4 * q * 4) / 4; T_, S_ = K(x >= tp + .25), K(x <= -300 * q); r = dict(d=d, vol=vol, bot=bot, s=s, m=int((int(t[n]) - pd.Timestamp(d).tz_localize("America/New_York").tz_convert("UTC").value) // 60_000_000_000), px=px)
                r["plain"] = tp if T_ < S_ else float(x[S_]) if S_ < 10**9 else float(x[-1])
                for v in XS:
                    A = K(x >= v * q); B = A + 1 + K(x[A+1:] <= 0) if A < 10**9 else 10**9
                    r[f"be{v}"] = tp if T_ < min(S_, B) else float(x[B]) if B < min(S_, 10**9) else float(x[S_]) if S_ < 10**9 else float(x[-1])
                rows.append(r)
    pd.DataFrame(rows).to_csv(os.path.join(TMP, f"be_part{sys.argv[1]}.csv"), index=False); print(f, len(rows)); sys.exit()
with contextlib.redirect_stdout(io.StringIO()): import manage_fit as MG
R = pd.concat([pd.read_csv(os.path.join(TMP, f"be_part{i}.csv"), parse_dates=["d"]) for i in range(len(files))]); R = R[R.vol == R.groupby("d").vol.transform("max")]
T = MG.T.copy(); T["h1"] = MG.lit["mss1h"]; T["m0"] = MG.run(4 * MG.q, 300 * MG.q)
for v in XS: T[f"m{v}"] = MG.run(4 * MG.q, 300 * MG.q, "be", v)
J = R.merge(T[["d", "bot", "s", "m", "px", "h1", "m0", "m1", "m2", "m3"]], on=["d", "bot", "s"], suffixes=("", "_1m")); OUT = []
def say(s=""): print(s); OUT.append(s)
say(f"BE ON TICKS | {R.d.min().date()} -> {R.d.max().date()}: {len(R)} trades on ticks, {len(J)} matched to the 1-minute model ({np.mean(abs(J.m-J.m_1m)<=1):.0%} within a minute)")
for nm, w in (("all trades", J.h1 | True), ("1H structure", J.h1)):
    say(f"\n   {nm}: {w.sum()} trades (points, before commission)")
    for a, b, lab in (("m0", "plain", "no management"), ("m1", "be1", "BE after +1"), ("m2", "be2", "BE after +2"), ("m3", "be3", "BE after +3")):
        g = lambda x: f"wins {np.mean(x>.3):4.0%}, at entry (+-1 tick) {np.sum(abs(x)<=.3):3d}, below {np.sum(x<-.3):3d}, worst {x.min():6.0f}, total {x.sum():+6.0f}"
        say(f"      {lab:14s} 1-minute model: {g(J[a][w])}\n      {'':14s} real ticks    : {g(J[b][w])}")
open(os.path.join(H, "be_ticks.md"), "w").write("\n".join(OUT) + "\n")
