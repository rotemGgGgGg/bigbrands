"""BOT NQ style on a PROP account: not 'is there an edge' but 'how often does it reach a payout before the account dies,
and how many $ come out per account bought'. Every start day 2020-2026 is a new account (Lucid Pro 25K funded rules below).
Strategy = the fingerprint bot (fp_hist.py: windows, 2m break, 1H+day+week trend, max 1 trade per window), MNQ, with
optional scale-in: add the same size every ADD pts against, up to NADD times; exit all at +TP from the AVERAGE price,
hard stop at -SL from the FIRST entry. Points scale with price (15 pts at 27,000); size scales so $ risk stays constant.
Variant is chosen on 2020-23 starts and judged once on 2024-26 starts (no peeking).
    python botnq\\fp_prop.py     (~5-10 min)  -> botnq\\fp_prop_results.txt
"""
import os, sys, itertools, numpy as np, pandas as pd
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "dfr"))
from fp_hist import bias_1h, WIN, j_of, REF
H = os.path.dirname(os.path.abspath(__file__))
# --- Lucid Pro 25K funded (from your card / our notes - CHECK on lucidtrading.com and correct here if different) ---
R = dict(mll=1000.0, lock=100.0, dll=600.0, cons=0.40, min_days=5, green=150.0, min_green=3, min_req=500.0,
         first_cap=1000.0, cap=1000.0, buffer=1100.0, split=0.90, fee=100.0, horizon=120)
MNQ = 2.0; COST_C = 1.0                                      # $ per MNQ point; $ round-turn cost per MNQ contract


def day_trades(S, B, i, P):
    """-> list of (pnl $, worst open $) for session i, trades taken in order, DLL applied."""
    s = S[i]; h, l, c, o = s["h"], s["l"], s["c"], s["o"]; so = o[0]; c5 = S[i - 5]["c"][-1]
    k_ = REF / c[700]; tp, sl, add = P["tp"] / k_, P["sl"] / k_, P["add"] / k_; n = P["mnq"] * k_   # pts scaled, size scaled
    out = []; day = 0.0
    for a, b in WIN:
        ja, jb = j_of(a), j_of(b); prev = {1: False, -1: False}; hit = None
        for k in range(ja + 1 if (ja + 1) % 2 else ja + 2, jb, 2):
            bh, bl = max(h[k - 1], h[k]), min(l[k - 1], l[k]); rh, rl = h[k - 1 - P["N"]:k - 1].max(), l[k - 1 - P["N"]:k - 1].min()
            for sd in (1, -1):
                br = bh > rh if sd == 1 else bl < rl; fr = br and not prev[sd]; prev[sd] = br
                if fr and hit is None and B[i, (k + 1) // 60 - 1] == sd and np.sign(c[k] - so) == sd and np.sign(c[k] - c5) == sd: hit = (k, sd)
            if hit: break
        if not hit: continue
        if P.get("rng") is not None:                         # placebo: same day and window, random minute and side
            k = int(P["rng"].integers(ja + 1, jb)); hit = (k, int(P["rng"].choice([-1, 1])))
        k, sd = hit; e0 = c[k]; fills = [e0]; res = None; worst = 0.0
        for m in range(k + 1, min(k + 61, 1380)):
            adv = (e0 - l[m]) if sd == 1 else (h[m] - e0)
            while len(fills) <= P["nadd"] and adv >= add * len(fills): fills.append(e0 - sd * add * len(fills))
            avg = np.mean(fills); q = n * len(fills)
            wpx = l[m] if sd == 1 else h[m]; w = (wpx - avg) * sd * q * MNQ; worst = min(worst, w)
            if day + w <= -R["dll"]: res = -R["dll"] - day; break            # DLL: flattened at the limit
            if adv >= sl: res = (-sl * sd + e0 - avg) * sd * q * MNQ; break
            fav = (h[m] - avg) if sd == 1 else (avg - l[m])
            if fav >= tp: res = tp * q * MNQ; break
        if res is None: res = (c[min(k + 60, 1379)] - np.mean(fills)) * sd * n * len(fills) * MNQ
        res -= COST_C * n * len(fills); out.append((res, worst)); day += res
        if day <= -R["dll"]: break
    return out


def account(days, start):
    """one funded account from day index start -> (payouts $ to you, blown?)"""
    bal = 0.0; peak = 0.0; floor = -R["mll"]; got = 0.0; npay = 0; cyc = []; i = start
    while i < min(len(days), start + R["horizon"]):
        tr = days[i]; d = 0.0
        for pnl, w in tr:
            if bal + d + w <= floor: return got, True
            d += pnl
        bal += d; cyc.append(d); i += 1
        if bal <= floor: return got, True
        peak = max(peak, bal); floor = min(peak - R["mll"], R["lock"]) if peak - R["mll"] < R["lock"] else R["lock"]
        prof = sum(cyc)
        if len(cyc) >= R["min_days"] and sum(x >= R["green"] for x in cyc) >= R["min_green"] and prof > 0 and max(cyc) <= R["cons"] * prof:
            req = min(R["first_cap"] if npay == 0 else R["cap"], bal - R["buffer"])
            if req >= R["min_req"]: got += req * R["split"]; bal -= req; npay += 1; cyc = []; peak = bal
    return got, False


if __name__ == "__main__":
    from dfr_zones import load, SYMBOL
    S = load(); B = bias_1h(S); yrs = np.array([s["d"].year for s in S]); L = []
    grid = [dict(N=N, tp=tp, sl=sl, add=add, nadd=na, mnq=m) for N, tp, (sl, add, na), m in itertools.product(
        (15, 30), (15, 20), ((30, 99, 0), (60, 99, 0), (60, 20, 1), (60, 15, 2), (90, 30, 2), (90, 20, 3)), (2, 4, 6))]
    rows = []
    for P in grid:
        days = [day_trades(S, B, i, P) if i >= 5 and yrs[i] >= 2020 else [] for i in range(len(S))]
        for part, (y0, y1) in (("IS", (2020, 2023)), ("OOS", (2024, 2026))):
            st = [i for i in range(len(S)) if y0 <= yrs[i] <= y1 and i + 10 < len(S)]
            res = [account(days, i) for i in st]; g = np.array([r[0] for r in res]); bl = np.array([r[1] for r in res])
            rows.append(dict(**P, part=part, accounts=len(st), p_payout=np.mean(g > 0), p_blown=bl.mean(), avg_out=g.mean(),
                             net=g.mean() - R["fee"]))
    D = pd.DataFrame(rows); IS = D[D.part == "IS"].sort_values("net", ascending=False)
    keys = ["N", "tp", "sl", "add", "nadd", "mnq"]
    L.append(f"BOT NQ style on Lucid Pro 25K funded - every start day = one account, {R['horizon']} days max. Rules: {R}")
    L.append("\nTop 10 on 2020-23 starts (chosen here):"); L.append(IS.head(10).to_string(index=False, float_format=lambda x: f'{x:.2f}'))
    b = IS.iloc[0]; o = D[(D.part == "OOS")]; o = o[(o[keys] == b[keys]).all(axis=1)]
    L.append("\nThe chosen variant on 2024-26 starts (judged once):"); L.append(o.to_string(index=False, float_format=lambda x: f'{x:.2f}'))
    nb = D[(D.part == "OOS") & (D.nadd == 0)].sort_values("net", ascending=False).head(3)
    L.append("\nFor comparison - no scale-in, best 3 on 2024-26:"); L.append(nb.to_string(index=False, float_format=lambda x: f'{x:.2f}'))
    # placebo: the chosen variant with random entry minute + side (same days / windows / count), 30 runs on 2024-26 starts
    st = [i for i in range(len(S)) if 2024 <= yrs[i] and i + 10 < len(S)]; nets = []
    for sd in range(30):
        Q = dict({k: b[k] for k in keys}, N=int(b["N"]), rng=np.random.default_rng(sd))
        days = [day_trades(S, B, i, Q) if i >= 5 and yrs[i] >= 2020 else [] for i in range(len(S))]
        g = np.array([account(days, i)[0] for i in st]); nets.append(g.mean() - R["fee"])
    real = float(o.net.iloc[0]) if len(o) else float("nan")
    L.append(f"\nPlacebo (chosen variant, random minute + side, 30 runs, 2024-26 starts): net per account mean {np.mean(nets):.0f} $, "
             f"range {np.min(nets):.0f}..{np.max(nets):.0f} $ | real {real:.0f} $ | random >= real in {np.mean(np.array(nets) >= real):.0%} of runs")
    D.to_csv(os.path.join(H, "fp_prop_grid.csv"), index=False)
    open(os.path.join(H, "fp_prop_results.txt"), "w").write("\n".join(L) + "\n"); print("\n".join(L))
