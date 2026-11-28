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


def levels(day):
    df = oi_for(day); S = nq_prev_close(day) / RATIO; d = pd.Timestamp(day)
    exp = pd.to_datetime(df.exp.astype(str)); df = df[exp >= d].copy(); exp = pd.to_datetime(df.exp.astype(str))
    df["T"] = ((exp - d).dt.days + 6.5 / 24) / 365                           # to the close of the expiry day
    near = df[(df.strike > S * 0.95) & (df.strike < S * 1.05)]
    def gex(spot, sub):
        g = gamma(spot, sub.strike.values, sub["T"].values, IV) * sub.oi.values * 100 * spot ** 2 * 0.01
        return g * sub.cp.values
    out = {"spot QQQ": S, "spot NQ": S * RATIO}
    for tag, sub in (("", near), (" 0DTE", near[near.exp == int(day.replace("-", ""))])):
        if not len(sub): continue
        g = gex(S, sub); sub = sub.assign(g=g)
        c = sub[sub.cp == 1].groupby("strike").g.sum(); p = sub[sub.cp == -1].groupby("strike").g.sum()
        out["Call Wall" + tag] = c.idxmax(); out["Put Wall" + tag] = p.idxmin()
        grid = np.linspace(S * 0.97, S * 1.03, 241); tot = np.array([gex(x, sub).sum() for x in grid])
        sgn = np.where(np.diff(np.sign(tot)) != 0)[0]
        if len(sgn): out["Gamma Flip" + tag] = grid[sgn[np.argmin(abs(grid[sgn] - S))]]
    conc = near.groupby("strike").oi.sum(); top = conc[(conc.index > S * 0.985) & (conc.index < S * 1.015)].sort_values(ascending=False)
    q = top.rank(pct=True)
    heavy = {k: ("[+++]" if q[k] > 0.9 else "[++]" if q[k] > 0.75 else "[+]") for k in top.index[:12]}
    return out, heavy


if __name__ == "__main__":
    day = sys.argv[1] if len(sys.argv) > 1 else "2026-10-29"
    out, heavy = levels(day)
    print(f"{day}  QQQ spot ~{out['spot QQQ']:.2f}  (NQ {out['spot NQ']:.0f}, ratio {RATIO}, IV {IV})")
    print("\nour levels (QQQ -> NQ):")
    for k, v in out.items():
        if k.startswith("spot"): continue
        print(f"  {k:16} QQQ {v:8.2f}  -> NQ {v * RATIO:9.0f}")
    print("\nheaviest strikes near spot (open interest, all expiries):")
    for k, tag in sorted(heavy.items(), reverse=True): print(f"  QQQ {k:7.1f} {tag:6} -> NQ {k * RATIO:9.0f}")
    if day in ALLO:
        print("\nallo's chart (NQ):")
        for k, v in ALLO[day].items(): print(f"  {k:20} {v}")
