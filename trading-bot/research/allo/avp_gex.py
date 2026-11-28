"""Rebuild GexSuite-style QQQ option levels from Databento open interest and check them against allo's chart.

Per trading day D (levels are "EOD": OI as published on the morning of D, spot = NQ close of D-1 / ratio):
  heavy strikes  : strikes with the most open interest near spot, ranked into [+], [++], [+++]
  call / put wall: strike with the largest call (put) gamma exposure, all expiries and 0DTE only
  gamma flip     : spot level where total dealer gamma (long calls, short puts convention) crosses zero
Gamma from Black-Scholes with one implied vol for all strikes (IV) - GexSuite's exact inputs are unknown.

    python allo/avp_gex.py                 # prints the levels for Oct 29 2026 next to allo's chart, in NQ points
    python allo/avp_gex.py 2026-11-20      # any other day
"""
import os, sys, glob, math, numpy as np, pandas as pd

DATA = os.path.join(os.path.expanduser(os.environ.get("EDGE_DATA", "~/edge-data")), "")
RATIO = 41.35                  # NQ / QQQ, read off allo's Oct 29 chart (QQQ 713 ~ NQ 29,480)
IV = 0.22
# allo's chart, Oct 29 2026 (NQ points, read off screenshot #78)
ALLO = {"2026-10-29": {"Gamma Flip [++]": 29890, "Gamma Flip 0DTE": 29810, "Put Wall 0DTE [+]": 29775,
                       "QQQ 718 [++]": 29690, "QQQ 716.5 [+]": 29625, "QQQ 713.5 [+++]": 29500,
                       "QQQ 713 [++]": 29480, "QQQ 712.5 [+++]": 29455}}


def oi_for(day):
    ym = day[:7]; z = np.load(DATA + f"opra/QQQ_OI_{ym}.npz"); d = int(day.replace("-", ""))
    m = z["day"] == d
    if not m.any(): sys.exit(f"no open interest rows for {day}")
    df = pd.DataFrame({k: z[k][m] for k in ("exp", "strike", "cp", "oi")})
    return df.groupby(["exp", "strike", "cp"], as_index=False).oi.max()      # same OI from several exchanges


def nq_prev_close(day):
    z = np.load(DATA + "databento/NQ.npz")
    t = pd.to_datetime(z["t"] * 60, unit="s", utc=True).tz_convert("America/New_York").tz_localize(None)
    s = pd.Series(z["c"], index=t); sess = (s.index + pd.Timedelta(hours=6)).normalize()
    closes = s.groupby(sess).last(); d = pd.Timestamp(day)
    return closes[closes.index < d].iloc[-1]


def gamma(S, K, T, iv):
    T = np.maximum(T, 0.5 / 365); d1 = (np.log(S / K) + 0.5 * iv ** 2 * T) / (iv * np.sqrt(T))
    return np.exp(-0.5 * d1 ** 2) / np.sqrt(2 * np.pi) / (S * iv * np.sqrt(T))


def levels(day, iv=IV):
    df = oi_for(day); S = nq_prev_close(day) / RATIO; d = pd.Timestamp(day)
    exp = pd.to_datetime(df.exp.astype(str)); df = df[exp >= d].copy(); exp = pd.to_datetime(df.exp.astype(str))
    df["dte"] = (exp - d).dt.days; df["T"] = (df.dte + 6.5 / 24) / 365
    near = df[(df.strike > S * 0.95) & (df.strike < S * 1.05)]
    def gex(spot, sub):
        return gamma(spot, sub.strike.values, sub["T"].values, iv) * sub.oi.values * 100 * spot ** 2 * 0.01 * sub.cp.values
    res = {}
    for tag, mx in (("0DTE", 0), ("<=1d", 1), ("<=3d", 3), ("<=7d", 7), ("<=30d", 30), ("all", 9999)):
        sub = near[near.dte <= mx]
        if not len(sub): continue
        g = sub.assign(g=gex(S, sub))
        c = g[g.cp == 1].groupby("strike").g.sum(); p = g[g.cp == -1].groupby("strike").g.sum()
        grid = np.linspace(S * 0.97, S * 1.03, 361); tot = np.array([gex(x, sub).sum() for x in grid])
        sg = np.where(np.diff(np.sign(tot)) != 0)[0]
        flips = sorted(grid[sg], key=lambda x: abs(x - S))[:2]
        oi = sub.groupby("strike").oi.sum(); top = oi[(oi.index > S * 0.98) & (oi.index < S * 1.02)].sort_values(ascending=False)[:8]
        res[tag] = dict(call=c.idxmax(), put=p.idxmin(), flips=flips, top=list(top.index))
    return S, res


if __name__ == "__main__":
    day = sys.argv[1] if len(sys.argv) > 1 else "2026-10-29"
    for iv in (0.18, 0.22, 0.28):
        S, res = levels(day, iv)
        print(f"\n{day}  IV {iv}  QQQ spot ~{S:.2f} (NQ {S * RATIO:.0f}); all prices below in NQ points")
        for tag, r in res.items():
            print(f"  {tag:6} call wall {r['call'] * RATIO:7.0f}  put wall {r['put'] * RATIO:7.0f}  gamma flip "
                  + " / ".join(f"{f * RATIO:.0f}" for f in r["flips"]))
            if iv == 0.22: print(f"         top OI strikes (QQQ): " + ", ".join(f"{k:g}" for k in r["top"]))
    if day in ALLO:
        print("\nallo's chart (NQ):  " + ",  ".join(f"{k} {v}" for k, v in ALLO[day].items()))
