"""Round 56d - can stop / vol sizing / a smaller weight make ASIA-VXN fit the book? Pre-registration: loop/RESULTS.md.
Choice on 2012-19, judge on 2020-26. One round; the question is closed after it.
    python loop\\r56_fix.py      -> loop\\r56_fix_results.txt
"""
import os, sys, json, math, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import r21_s1_poc_ifvg as S1
from r54_58 import pct
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)
TICK, XM = 0.25, 540


def nights(stop):
    """session date -> (net return, R) ; R = previous 20 sessions' average 18:00-03:00 range in % of price"""
    S = S1.load("NQ"); out = {}; rg = []
    for s in S:
        r_now = float(s["h"][:XM].max() - s["l"][:XM].min()) / float(s["o"][0])
        if s["d"].year >= 2012 and len(rg) >= 20:
            q = pct(s["d"])
            if q is not None and q > 0.67:
                e = float(s["o"][0]); x = float(s["o"][XM]); R = float(np.mean(rg[-20:]))
                if stop:
                    sp = e - 1.5 * R * e
                    if (s["l"][:XM] <= sp).any(): x = sp - TICK
                out[s["d"].normalize()] = ((x - e - S1.COSTS["NQ"]) / e, R)
        rg.append(r_now)
    return out


def sharpe(x): return float(x.mean() / x.std() * math.sqrt(252)) if x.std() > 0 else float("nan")
def mdd(x): e = x.cumsum(); return float((e - e.cummax()).min())


def leg_lab(T, k):
    s = pd.Series(T[k]["r"], index=pd.to_datetime(T[k]["t"]).normalize()); return s.groupby(level=0).sum()


if __name__ == "__main__":
    T = json.load(open(os.path.join(H, "..", "lab", "trades.json")))
    base = pd.DataFrame({"rdm": leg_lab(T, "rdm"), "gotobi": leg_lab(T, "gotobi")})
    idx = pd.bdate_range("2012-01-01", base.index.max()); base = base.reindex(idx).fillna(0.0)
    IS, OS = idx.year <= 2019, idx.year >= 2020
    w0 = {k: 1.0 / base.loc[IS, k].std() for k in base}
    B0 = sum(base[k] * w0[k] for k in base); unit = B0[IS].abs().mean(); B0 = B0 / unit
    ref = dict(s_is=sharpe(B0[IS]), s_os=sharpe(B0[OS]), d_is=mdd(B0[IS]), d_os=mdd(B0[OS]))
    say(f"BOOK WITHOUT (RDM + Gotobi): Sharpe 2012-19 {ref['s_is']:+.2f} | 2020-26 {ref['s_os']:+.2f} | max DD 2012-19 {ref['d_is']:+.1f} | 2020-26 {ref['d_os']:+.1f} (book R)\n")
    say(f"{'variant':26} | 2012-19 Sharpe  DD     | 2020-26 Sharpe  DD     | worst book day 2020-26")
    res = {}
    for stop in (False, True):
        N = nights(stop); r = pd.Series({d: v[0] for d, v in N.items()}); R = pd.Series({d: v[1] for d, v in N.items()})
        medR = float(R[R.index.year <= 2019].median())
        for size in ("flat", "vol"):
            a = (r * (medR / R) if size == "vol" else r).groupby(level=0).sum().reindex(idx).fillna(0.0)
            wa = 1.0 / a[IS].std()
            for wm in (1.0, 0.5):
                B = (B0 * unit + a * wa * wm) / unit
                k = f"{'stop' if stop else 'nostop'}/{size}/w{wm:g}"
                res[k] = dict(s_is=sharpe(B[IS]), s_os=sharpe(B[OS]), d_is=mdd(B[IS]), d_os=mdd(B[OS]), worst=B[OS].min(), wd=B[OS].idxmin())
                x = res[k]; say(f"{k:26} | {x['s_is']:+6.2f}  {x['d_is']:+7.1f}   | {x['s_os']:+6.2f}  {x['d_os']:+7.1f}   | {x['worst']:+.1f} ({x['wd'].date()})")
    ok = {k: v for k, v in res.items() if v["d_is"] >= ref["d_is"]} or res
    pick = max(ok, key=lambda k: ok[k]["s_is"]); x = res[pick]
    say(f"\nCHOSEN on 2012-19: {pick} (Sharpe {x['s_is']:+.2f} vs {ref['s_is']:+.2f}, DD {x['d_is']:+.1f} vs {ref['d_is']:+.1f}"
        f"{'; no variant kept the 2012-19 drawdown' if not any(v['d_is'] >= ref['d_is'] for v in res.values()) else ''})")
    j1, j2 = x["s_os"] > ref["s_os"], x["d_os"] >= ref["d_os"]
    say(f"JUDGE 2020-26: Sharpe {x['s_os']:+.2f} vs {ref['s_os']:+.2f} {'PASS' if j1 else 'fail'} | max DD {x['d_os']:+.1f} vs {ref['d_os']:+.1f} {'PASS' if j2 else 'fail'}")
    say("VERDICT round 56d: " + (f"JOIN the book as {pick} (forward paper first)" if j1 and j2 else "does NOT join the book - question closed; stays WATCH on paper"))
    open(os.path.join(H, "r56_fix_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
