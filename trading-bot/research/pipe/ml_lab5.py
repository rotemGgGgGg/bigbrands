"""ML LAB 5 - is ml_lab4 A a TIMING edge, or just "be long NQ intraday"? A was 96 % longs and beat always-long at its own
entry times, but that comparison keeps A's times. The right null for a long-timing book: the same number of long
30-minute holds, each at the SAME time of day in the SAME quarter, on a random day. Written before the run:
  TIMING REAL  A's longs net > the 95th percentile of 2,000 such random books AND daily Sharpe > 0
  otherwise    the money is the hour of day / the market's rise, not the model
Also: by year against the null's median, and the best / worst tenth of the model's confidence among the longs.
    python pipe\\ml_lab5.py [trades.csv]      (default pipe\\out\\ml_lab4_debias_NQ_trades.csv) -> pipe\\out\\ml_lab5_NQ.md
"""
import os, sys, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
from data import hm, MK
import ml_lab
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)


def main(path):
    m_ = MK["NQ"]; T = pd.read_csv(path, parse_dates=["d"]); L = T[T.sd == 1].copy()
    D = ml_lab.build("NQ", horizons=(30,), extras=True); D = D[D.x_live & ~D.x_roll & D.x_live30 & (D.m + 30 <= hm("15:59"))]
    D = D[D.fwd30.notna() & (D.d >= L.d.min())].reset_index(drop=True); D["q"] = D.d.dt.to_period("Q")
    usd = lambda f: (f - m_["slip"]) * m_["pv"] - m_["comm"]
    days = pd.DatetimeIndex(sorted(D.d.unique()))
    def sh(dates, u):
        d = np.bincount(days.get_indexer(pd.DatetimeIndex(dates)), weights=u, minlength=len(days)); return ml_lab.sharpe(d)
    real = usd(L.f.values); R = float(real.sum()); RS = sh(L.d, real)
    L["q"] = L.d.dt.to_period("Q"); groups = {k: g.fwd30.values for k, g in D.groupby(["q", "m"])}
    dgroups = {k: g.d.values for k, g in D.groupby(["q", "m"])}
    keys = list(zip(L.q, L.m)); miss = sum(k not in groups for k in keys)
    rng = np.random.default_rng(9); nets, shs, yrs = [], [], []
    yy = L.d.dt.year.values
    for _ in range(2000):
        f = np.empty(len(keys)); dd = np.empty(len(keys), dtype="datetime64[ns]")
        for i, k in enumerate(keys):
            g = groups.get(k)
            if g is None: f[i] = np.nan; continue
            j = rng.integers(len(g)); f[i] = g[j]; dd[i] = dgroups[k][j]
        ok = ~np.isnan(f); u = usd(f[ok]); nets.append(u.sum()); shs.append(sh(dd[ok], u))
        yrs.append(pd.Series(u).groupby(yy[ok]).sum())
    nets = np.array(nets); p = (1 + (nets >= R).sum()) / (1 + len(nets)); bar = float(np.percentile(nets, 95))
    say(f"ML LAB 5 NQ | {len(L):,} long trades from {os.path.basename(path)} ({len(T) - len(L)} shorts left out), {miss} without a same-slot match")
    say(f"   A's longs: net ${R:+,.0f}, daily Sharpe {RS:+.2f}")
    say(f"   random longs at the same time of day, same quarter (2,000 books): median ${np.median(nets):+,.0f}, 95% ${bar:+,.0f}, Sharpe median {np.median(shs):+.2f} -> p {p:.3f}")
    Y = pd.concat(yrs, axis=1).median(axis=1); ry = pd.Series(real).groupby(yy).sum()
    say("   by year (A vs random median): " + " | ".join(f"{y}: ${ry[y]:+,.0f} vs ${Y.get(y, 0):+,.0f}" for y in ry.index))
    q = L.p.rank(pct=True).values
    for lab, k in (("most confident tenth", q >= 0.9), ("least confident tenth", q <= 0.1)):
        if k.any(): say(f"   {lab}: {int(k.sum())} trades, avg ${real[k].mean():+.2f}")
    v = "TIMING REAL - the model picks better long times than the clock does" if R > bar and RS > 0 else "NOT TIMING - the money is the hour of day / the market's rise"
    say(f"VERDICT: {v}")
    os.makedirs(os.path.join(H, "out"), exist_ok=True); open(os.path.join(H, "out", "ml_lab5_NQ.md"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(H, "out", "ml_lab4_debias_NQ_trades.csv"))
