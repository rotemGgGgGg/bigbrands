"""EXHAUST LAB - flow_lab's INFO on 256 days (MNQ, real aggressor side): after EXHAUST (a burst of aggressive buying
makes a new day high, then 5 s without a new one -> fade; mirror for lows) the mid price moved +2.5 / +5.2 / +10.3 ticks
the fade's way at 10 / 30 / 60 s (t 2.0 / 2.4 / 3.3, 1,762 signals). The trades in flow_lab lost because a 4-8 tick
target cut the big moves. CAVEAT: the lead was seen on all 256 days (no unseen period left) and was 1 of 15 INFO cells.
Here: the fade held for a FIXED time - H 30 / 60 / 120 / 300 s - entered at the quote (taker), out at the quote, with only
a 40-tick disaster stop; W 10 / 30 s, K 3 / 5 (16 books). Reported: each half, each month, mean / median / trimmed mean
(top and bottom 5 % cut), share of the profit from the best 10 trades, and the random-side family null.
Costs: NQ mini by default ($0.40 per MNQ-sized unit + the spread), --micro for $1.24.
    python pipe\\exhaust_lab.py      -> pipe\\out\\exhaust_lab.md
"""
import os, sys, itertools, numpy as np, pandas as pd
H_ = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H_)
from data import DATA
import flow_lab as F
TICK, PV, COMM = 0.25, 2.0, (1.24 if "--micro" in sys.argv else 0.40)
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)


def hold(D, s, side, H, stop=40):
    e = s + 1; n = len(D["c"])
    if e + 1 >= n: return None
    ent = D["ask"][e] if side == 1 else D["bid"][e]; end = min(e + H, n - 1); stp = ent - side * stop * TICK
    for i in range(e + 1, end + 1):
        if (D["l"][i] <= stp) if side == 1 else (D["h"][i] >= stp): return (stp - side * TICK - ent) * side * PV - COMM
    x = D["bid"][end] if side == 1 else D["ask"][end]; return (x - ent) * side * PV - COMM


def main():
    z = np.load(os.path.join(DATA, "ticks", "MNQ_flow_1s.npz")); days = pd.to_datetime(z["day"], unit="D")
    Z = {k: z[k] for k in ("c", "h", "l", "bid", "ask", "bv", "sv")}; Ds = [{k: Z[k][i].astype(float) for k in Z} for i in range(len(days))]
    half = len(days) // 2; rng = np.random.default_rng(4); rows = []
    say(f"EXHAUST LAB | {len(days)} days {days[0].date()} -> {days[-1].date()} | fade held a fixed time, taker fills, ${COMM:.2f} + spread")
    for W, K, H in itertools.product((10, 30), (3, 5), (30, 60, 120, 300)):
        R = []
        for di, D in enumerate(Ds):
            busy = -1
            for s, side in sorted(F.signals(D, "EXHAUST", W, K)):
                if s <= busy: continue
                u, v = hold(D, s, side, H), hold(D, s, -side, H)
                if u is None: continue
                R.append((di, u, v)); busy = s + H
        R = np.array(R) if R else np.zeros((0, 3))
        def st(x):
            if len(x) < 10: return f"n {len(x):4d}"
            tt = x.mean() / x.std(ddof=1) * np.sqrt(len(x)); q = np.sort(x); k = len(q) // 20; tm = q[k:len(q) - k].mean() if len(q) > 40 else q.mean()
            return f"n {len(x):4d} ${x.sum():>7,.0f} avg {x.mean():+5.2f} med {np.median(x):+5.2f} trim {tm:+5.2f} win {100 * (x > 0).mean():3.0f}% t {tt:+5.2f}"
        a, b = R[R[:, 0] < half, 1], R[R[:, 0] >= half, 1]
        nt = [ (lambda x: x.mean() / x.std(ddof=1) * np.sqrt(len(x)) if len(x) > 9 else -9)(np.where(rng.random(len(R)) < .5, R[:, 2], R[:, 1])) for _ in range(300)]
        allx = R[:, 1]; t_all = allx.mean() / allx.std(ddof=1) * np.sqrt(len(allx)) if len(allx) > 9 else 0
        top10 = np.sort(allx)[-10:].sum() if len(allx) >= 10 else 0
        rows.append((W, K, H, t_all, np.array(nt), R))
        say(f"   W {W:2d}s K {K} hold {H:3d}s | first half {st(a)} | second half {st(b)} | all t {t_all:+.2f}, best 10 trades ${top10:,.0f} of ${allx.sum():,.0f}")
    fam = float(np.percentile(np.max(np.stack([r[4] for r in rows]), 0), 95)); best = max(rows, key=lambda r: r[3])
    W, K, H, tb, _, R = best
    say(f"\n## best on all days: W {W}s K {K} hold {H}s, t {tb:+.2f} vs family bar (random sides) {fam:+.2f} -> {'ABOVE the bar' if tb > fam else 'below the bar'}")
    mo = pd.Series(R[:, 1], index=[days[int(i)].to_period('M') for i in R[:, 0]]).groupby(level=0).agg(['count', 'sum'])
    say("   by month: " + " | ".join(f"{p} n {int(r['count'])} ${r['sum']:+,.0f}" for p, r in mo.iterrows()))
    say("   Seen on all 256 days: even above the bar this is a lead for paper trading, not a proven edge.")
    os.makedirs(os.path.join(H_, "out"), exist_ok=True); open(os.path.join(H_, "out", "exhaust_lab.md"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")


if __name__ == "__main__":
    main()
