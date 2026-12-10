"""Rounds 61-62 - CFTC positioning (Traders in Financial Futures) for NQ (sister ES). Pre-registration: loop/RESULTS.md "Rounds 61-62".
  61 against crowded leveraged funds (hedge funds / CTAs)   62 with big weekly asset-manager flows
    cd C:\\Users\\User\\bigbrands\\trading-bot\\research
    git pull
    python loop\\r61_62.py [--check]   -> loop\\r61_62_results.txt
Data: loop/cot/TFF_209742.csv (Nasdaq mini) and TFF_13874A.csv (E-mini S&P), CFTC public reporting API. Positions are as of
Tuesday and published Friday 15:30 NY, so a report is first used by the first session dated AFTER that Friday.
"""
import os, sys, datetime as dt, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import battery as B
import r21_s1_poc_ifvg as S1
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)
COSTS = {"NQ": 1.0, "ES": 0.5}; R0, X1555 = 930, 1314; LB = 156          # 3 years of weekly reports
CODE = {"NQ": "209742", "ES": "13874A"}


def cot(sym):
    c = pd.read_csv(os.path.join(H, "cot", f"TFF_{CODE[sym]}.csv"))
    c.columns = ["d", "oi", "dl", "ds", "al", "as_", "ll", "ls", "nl", "ns"]
    c["d"] = pd.to_datetime(c.d).dt.normalize(); c = c.sort_values("d").drop_duplicates("d").reset_index(drop=True)
    c["lev"] = (c.ll - c.ls) / c.oi; c["am"] = (c.al - c.as_) / c.oi; c["dam"] = c.am.diff()
    pr = lambda x: pd.Series([np.nan] * LB + [float((x[i - LB:i] < x[i]).mean()) for i in range(LB, len(x))], index=c.index)
    c["plev"] = pr(c.lev.values); c["pdam"] = pr(c.dam.abs().values)
    c["use"] = c.d + pd.Timedelta(days=3)                                    # the Friday it is published
    return c


def weeks(sym):
    """the sessions after each report's Friday, up to the next Friday (one report -> one week's hold)."""
    S = S1.load(sym); C = cot(sym); dd = np.array([np.datetime64(s["d"].normalize()) for s in S]); out = []
    for _, r in C.iterrows():
        a = np.datetime64(r.use) ; b = np.datetime64(r.use + pd.Timedelta(days=7))
        ss = [S[i] for i in np.where((dd > a) & (dd <= b))[0]]
        if len(ss) >= 3 and ss[-1]["d"].year >= 2012: out.append((r, ss))
    return out


_W = {}
def hold(sym, side, ss, cost_mult, late):
    g = 1.0
    for j, s in enumerate(ss):
        a = float(s["o"][R0 + late]) if j == 0 else float(s["o"][0])
        b = float(s["c"][X1555 + late]) if j == len(ss) - 1 else float(s["c"][-1])
        g *= b / a
    return (ss[-1]["d"], side * (g - 1), COSTS[sym] * cost_mult / float(ss[0]["o"][R0 + late]))


def r61(sym, thr, cost_mult=1.0, late=0, control=False, detail=False):
    """SHORT the week when leveraged-fund net long / OI is above its thr percentile of 3 years, LONG when below 1-thr.
    control: weeks in the middle (0.4-0.6), side = against the side of 0.5 (the same rule with a weak signal)."""
    if sym not in _W: _W[sym] = weeks(sym)
    out = []
    for r, ss in _W[sym]:
        p = r.plev
        if np.isnan(p): continue
        if control: ok = 0.4 <= p <= 0.6
        else: ok = p > thr or p < 1 - thr
        if not ok or p == 0.5: continue
        side = -1 if p > 0.5 else 1
        out.append(hold(sym, side, ss, cost_mult, late) + ((r.d, p, r.lev) if detail else ()))
    return out


def r62(sym, thr, cost_mult=1.0, late=0, control=False, detail=False):
    """WITH the asset managers: side = sign of this report's weekly change in their net long / OI, only when |change| is above
    its thr percentile of 3 years. control: |change| below the 0.5 percentile, same side rule."""
    if sym not in _W: _W[sym] = weeks(sym)
    out = []
    for r, ss in _W[sym]:
        p = r.pdam
        if np.isnan(p) or np.isnan(r.dam) or r.dam == 0: continue
        if (p >= 0.5) if control else (p <= thr): continue
        side = 1 if r.dam > 0 else -1
        out.append(hold(sym, side, ss, cost_mult, late) + ((r.d, p, r.dam) if detail else ()))
    return out


def stat(rows, y0, y1):
    net = np.array([g - c for d, g, c, *_ in rows if y0 <= d.year <= y1])
    return (len(net), 1e4 * net.mean() if len(net) else 0.0, B._t(net) if len(net) > 2 else 0.0, 100 * np.mean(net > 0) if len(net) else 0.0)


def choose(rnd, fn, grid, label):
    say(f"\n=== ROUND {rnd} === choice on 2012-19 (highest t, n >= 30)")
    best = None
    for v in grid:
        a = stat(fn("NQ", v), 2012, 2019)
        say(f"  {label} {v}: n {a[0]:4d} | avg {a[1]:+6.1f} bp | t {a[2]:+5.2f} | win {a[3]:.0f}%")
        if a[0] >= 30 and (best is None or a[2] > best[1][2]): best = (v, a)
    if best is None: say("no variant with n >= 30 -> DEAD"); return None
    say(f"CHOSEN: {label} {best[0]} (2012-19 t {best[1][2]:+.2f}, n {best[1][0]})"); return best[0]


def go(rnd, name, fn, grid, label):
    v = choose(rnd, fn, grid, label)
    if v is None: return "DEAD"
    def make(data="main", cost_mult=1.0, late=0, control=False):
        return [r[:3] for r in fn("NQ" if data == "main" else "ES", v, cost_mult, late, control)]
    return B.run(f"r{rnd} {name} ({label} {v}) NQ (sister ES)", make, sister=True, say=say)


if __name__ == "__main__":
    S = S1.load("NQ"); E = S1.load("ES"); C = cot("NQ")
    say(f"NQ {S[0]['d'].date()} .. {S[-1]['d'].date()} | ES {E[0]['d'].date()} .. {E[-1]['d'].date()} | COT {C.d.iloc[0].date()} .. {C.d.iloc[-1].date()} ({len(C)} reports)")
    if "--check" in sys.argv:
        for r in r61("NQ", 0.8, detail=True)[:3]: say(f"  61: report {r[3].date()} pct {r[4]:.2f} lev {r[5]:+.3f} -> week ending {r[0].date()} {1e4 * (r[1] - r[2]):+.1f} bp")
        for r in r62("NQ", 0.8, detail=True)[:3]: say(f"  62: report {r[3].date()} pct {r[4]:.2f} dAM {r[5]:+.4f} -> week ending {r[0].date()} {1e4 * (r[1] - r[2]):+.1f} bp")
        sys.exit()
    R = {61: go(61, "against crowded leveraged funds", r61, (0.8, 0.9), "pct"),}
    say(f"VERDICT round 61: {R[61]}")
    R[62] = go(62, "with big asset-manager flows", r62, (0.7, 0.8), "pct")
    say(f"VERDICT round 62: {R[62]}")
    open(os.path.join(H, "r61_62_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
