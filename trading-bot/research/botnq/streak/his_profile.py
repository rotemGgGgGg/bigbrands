"""Can Eliav's two entries give his PROFILE: about 30 trades a month, few losers, one or two accounts? BOT 1 (range 00:00-06:00, until 10:00) + BOT 2 (09:00-10:05, until 13:00), one position at a time,
every target / stop / adds / filter, 1-minute bars with realistic fills, MFFU Rapid 150K. Chosen on Oct 2023 - 15 Dec 2025, judged on the year after and on 2011 - Oct 2023.   python his_profile.py -> his_profile.json"""
import json, time, numpy as np, pandas as pd, target_search as T; from multiprocessing import Pool; Y, F = T.Y, T.F; R = T.R
BOTS = ((0, 360, 240), (540, 605, 175)); FL = {"none": {}, "day": dict(dirn=1), "trend": dict(tr=1), "day+trend": dict(dirn=1, tr=1), "vol": dict(vol=1)}; DW = (-1, 0, 1, 2, 3, 4)
G = [(t, s, n, x) for t in (3, 4, 6, 8, 10, 15, 20, 30) for s in (40, 60, 80, 120, 200, 300) for n, x in ((0, 0), (1, 20), (2, 20), (1, 40)) if n * x < s]
def base(how):
    if how in T.ZZ: return T.ZZ[how]
    Z = T.Z_(); g = np.concatenate([Y.signals(Z, *b) for b in BOTS]); bot = np.repeat([0, 1], [len(Y.signals(Z, *b)) for b in BOTS]); f = Y.scale(Z, how, None); di = g[:, 0].astype(int); ok = np.isfinite(f[di]) & ((Z["days"][di] >= Y.CUT) if how == "raw" else ((Z["days"][di] < Y.CUT) & (Z["days"][di] >= "2011-01-03"))); o = np.lexsort((g[:, 2], g[:, 0])); o = o[ok[o]]; g, bot, di = g[o], bot[o], di[o]
    cl = pd.Series(np.array([pd.Series(r).last_valid_index() for r in Z["M"]["c"][:, ::1]]) if False else np.nan_to_num(pd.DataFrame(Z["M"]["c"][:, :Y.O + 960]).ffill(axis=1).values[:, -1], nan=np.nan)); up = (cl.shift(1) > cl.rolling(20).mean().shift(1)).values; av = pd.Series(Z["adr"] / Z["op"]); hv = (av > av.rolling(250, min_periods=60).median()).values
    T.ZZ[how] = Z, f, g, bot, dict(day=(g[:, 3] - Z["op"][di]) * g[:, 1] > 0, trend=np.where(up[di], 1, -1) == g[:, 1], vol=hv[di], dw=Z["days"].weekday.values[di]); return T.ZZ[how]
def trades(cfg, fl, dw, how="raw"):
    Z, f, g, bot, m = base(how); k = m["dw"] != dw
    for q in ([] if fl == "none" else fl.split("+")): k = k & m[q]
    g, b = g[k], bot[k]; p, ex, ad, w = T.ZZ.setdefault((how, cfg), Y.sim(Z, base(how)[2], f, *cfg)) if (how, cfg) not in T.ZZ else T.ZZ[how, cfg]; p, ex, ad, w = p[k], ex[k], ad[k], w[k]; keep = np.ones(len(g), bool); last = (-1, -1)
    for i in range(len(g)):
        if g[i, 0] == last[0] and g[i, 2] <= last[1]: keep[i] = False
        else: last = (g[i, 0], ex[i])
    di = g[:, 0].astype(int); return pd.DataFrame(dict(di=di, day=Z["days"][di], side=g[:, 1], minute=g[:, 2], pts=p, ex=ex, adds=ad, worst=w))[keep].reset_index(drop=True)
def acct(D, n):
    E, L = F.evals(R, D, n), F.funds(R, D, n, 0); c = F.path(R, D, E, L, 0)[0]; z = [F.path(R, D, E, L, s)[0] for s in range(0, max(1, len(D) // 3), 8)]; return dict(size=n, mo=float(np.mean([q["permonth"] for q in z])), lo=min(q["permonth"] for q in z), bought=c["bought"], burned=c["failed"] + c["funded_lost"], payouts=c["payouts"], net=c["net"], first=c["first"], per38=float(np.mean([q["bought"] / q["months"] * 38 for q in z])))
def one(cfg):                                                                             # stage 1: trades only
    out = []
    for fl in FL:
        for dw in DW:
            X = trades(cfg, fl, dw); a, b = X[X.day < T.SPLIT], X[X.day >= T.SPLIT]; mon = len(a) / 25.8
            if mon >= 22: out.append(dict(cfg=cfg, fl=fl, dw=dw, month=mon, sel=T.desc(a.pts), last=T.desc(b.pts)))
    return out
def two(q):                                                                               # stage 2: accounts; size chosen on the choosing period
    cfg = q["cfg"]; X = trades(cfg, q["fl"], q["dw"]); D = T.days(X, cfg, "raw"); cut = T.SPLIT.toordinal(); A = [d for d in D if d[0] < cut]; B = [d for d in D if d[0] >= cut]; full = (cfg[2] + 1) * (cfg[1] + 1.42) - cfg[3] * cfg[2] * (cfg[2] + 1) / 2; N = sorted({max(1, int(4500 / z / (2 * full))) for z in (1, 1.6, 2.5)}); r = [(n, acct(A, n)) for n in N if n * (cfg[2] + 1) <= R["fcap"]]
    if not r: return None
    n, w = max(r, key=lambda z: z[1]["mo"]); return dict(q, acc_sel=w, acc_last=acct(B, n), acc_all=acct(D, n), old=T.desc(trades(cfg, q["fl"], q["dw"], "price").pts)["mean"])
if __name__ == "__main__":
    t0 = time.time(); T.Z_()
    with Pool(8) as p:
        S = [q for r in p.imap_unordered(one, G, 1) for q in r]; pos = [q for q in S if q["sel"]["mean"] > 0]; print(f"{time.time()-t0:.0f}s stage 1: {len(S)} versions with 22+ trades a month, {len(pos)} make money in the choosing period, {sum(q['last']['mean'] > 0 for q in pos)} of those also in the next year", flush=True)
        for c in ((3, 60, 0, 0), (4, 60, 0, 0), (3, 300, 0, 0), (10, 200, 2, 20)): [print("   plain", c, {k: (round(100 * q[k]["win"], 1), q[k]["losers"], q[k]["n"], round(q[k]["mean"], 2)) for k in ("sel", "last")}) for q in S if q["cfg"] == c and q["fl"] == "none" and q["dw"] == -1]
        W = sorted(pos, key=lambda q: -q["sel"]["t"])[:70] + sorted(pos, key=lambda q: -q["sel"]["avg"])[:40]; W = list({(q["cfg"], q["fl"], q["dw"]): q for q in W}.values()); O = [q for q in p.imap_unordered(two, W, 1) if q]
    print(f"{time.time()-t0:.0f}s stage 2: {len(O)} versions on accounts")
    def sh(q): c, s, l, a, b, z = q["cfg"], q["sel"], q["last"], q["acc_sel"], q["acc_last"], q["acc_all"]; print(f"  t{c[0]} s{c[1]} adds {c[2]}x{c[3]} {q['fl']} no-day {q['dw']} | {q['month']:.0f}/mo win {s['win']:.1%} L{s['losers']} streak {s['avg']:.0f}/{s['longest']} mean {s['mean']:+.2f} -> next year {l['win']:.1%} L{l['losers']} {l['mean']:+.2f} | {a['size']} MNQ ${a['mo']:,.0f}/mo bought {a['bought']} -> ${b['mo']:,.0f}/mo bought {b['bought']} pays {b['payouts']} | whole: bought {z['bought']} burned {z['burned']} pays {z['payouts']} net {z['net']:,.0f} mo {z['mo']:,.0f} | old {q['old']:+.2f}")
    print("best by account money, chosen to Dec 2025"); [sh(q) for q in sorted(O, key=lambda q: -q["acc_sel"]["mo"])[:10]]
    few = [q for q in O if q["acc_sel"]["bought"] <= 2 and q["acc_sel"]["payouts"] > 0]; print(f"his profile (at most 2 accounts and payouts, choosing period): {len(few)}"); [sh(q) for q in sorted(few, key=lambda q: -q["acc_sel"]["mo"])[:12]]
    al = [q for q in O if q["acc_all"]["bought"] <= 3 and q["acc_all"]["payouts"] > 5]; print(f"hindsight: at most 3 accounts over the whole period: {len(al)}"); [sh(q) for q in sorted(al, key=lambda q: -q["acc_all"]["net"])[:12]]
    print("next year after choosing: median account $/month, all versions", round(np.median([q["acc_last"]["mo"] for q in O])), "| his-profile versions", round(np.median([q["acc_last"]["mo"] for q in few])) if few else "-", "| share positive", round(np.mean([q["acc_last"]["mo"] > 0 for q in few]), 2) if few else "-")
    json.dump(O, open("his_profile.json", "w"), default=float)
