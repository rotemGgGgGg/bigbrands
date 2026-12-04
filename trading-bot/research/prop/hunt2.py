"""Prop Hunt round 2 - judged the way the business makes money: $ per $81 eval bought (lucid.py), plus the raw edge.
Period 2020-26 only, REAL points (no price scaling: $ per point is what the account sees).
  pick  : every setup x target x loss size x MNQ size, chosen on starts in 2020-22, judged once on starts in 2023-26.
  eval  : P(one 20-MNQ trade at the setup's entry makes +31.25 before -25 pts), measured on the setup's own events.
  bar   : win rate above the coin line L/(L+1) and above the same minutes with a random side; $ above the placebo.
New high-win-rate setups next to round 1's: VWAP 2-sigma fade, failed-break fade, and small targets.
    python prop\\hunt2.py     (~10-20 min)  -> prop\\hunt2_results.txt, edge-lab\\public\\js\\prop\\results.js
"""
import os, sys, json, datetime, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import hunt
from hunt import setups, first_touch, J, DESC, bias_1h
from lucid import RULES, USD, funded
TPS, LS, SIZES, COST, HOLD = (5, 8, 12, 20, 30), (2, 3, 4, 5), (2, 4, 6, 10), 0.5, 120
MIN_EV, MIN_N = 100, 50
DESC = dict(DESC, vwap2s_fade="RTH VWAP 2-sigma band (from 09:30), first touch 10:00-15:00, fade",
            failed_break="new 30-min high/low by >= 3 pts, closes back inside within 3 min -> fade at the close (09:30-15:00)")


def more_setups(S):
    E = {"vwap2s_fade": [], "failed_break": []}
    for i, s in enumerate(S):
        h, l, c, v = s["h"], s["l"], s["c"], np.maximum(s["v"], 1); a = J(9, 30)
        tp_ = (h + l + c) / 3; cv = np.cumsum(tp_[a:] * v[a:]) / np.cumsum(v[a:]); var = np.cumsum(v[a:] * tp_[a:] ** 2) / np.cumsum(v[a:]) - cv ** 2
        sd = np.sqrt(np.maximum(var, 0)); done = set()
        for k in range(J(10, 0), J(15, 0)):
            vw, s2 = cv[k - a - 1], 2 * sd[k - a - 1]
            if 1 not in done and h[k] >= vw + s2: E["vwap2s_fade"].append((i, k, -1, vw + s2, True)); done.add(1)
            if -1 not in done and l[k] <= vw - s2: E["vwap2s_fade"].append((i, k, 1, vw - s2, True)); done.add(-1)
        used = set()
        for k in range(J(9, 30), J(15, 0)):
            rh, rl = h[k - 30:k].max(), l[k - 30:k].min()
            for up in (True, False):
                if up in used: continue
                if (h[k] >= rh + 3) if up else (l[k] <= rl - 3):
                    for m in range(k, k + 3):
                        if (c[m] < rh) if up else (c[m] > rl): E["failed_break"].append((i, m, -1 if up else 1, c[m], False)); used.add(up); break
    return E


def paths(S, ev):
    """per event and side (real, opposite): cumulative favourable / adverse excursion over HOLD minutes (pts)."""
    out = []
    for i, k, sd, px, lvl in ev:
        s = S[i]; h, l, c = s["h"], s["l"], s["c"]; b = min(k + 1 + HOLD, 1380); kk = k + 1; P = []
        for d in (sd, -sd):
            if kk >= b: P.append(None); continue
            fav = np.maximum.accumulate((h[kk:b] - px) if d == 1 else (px - l[kk:b]))
            adv = np.maximum.accumulate((px - l[kk:b]) if d == 1 else (h[kk:b] - px))
            a0 = max(0.0, (px - l[k]) if d == 1 else (h[k] - px)) if lvl else 0.0
            P.append((fav, np.maximum(adv, a0), a0, (c[b - 1] - px) * d))
        out.append(P)
    return out


def trade(p, tp, sl):
    """-> (pts incl. cost, worst open pts) for one path"""
    fav, adv, a0, last = p
    if a0 >= sl: return -sl - COST, -sl
    hs, ht = adv >= sl, fav >= tp; ia = np.argmax(hs) if hs.any() else 10**9; ib = np.argmax(ht) if ht.any() else 10**9
    if ia <= ib and ia < 10**9: return -sl - COST, -sl
    if ib < 10**9: return tp - COST, -float(adv[ib])
    return last - COST, -float(adv[-1])


def evaluate(S, E, prefix, title):
    yr = np.array([s["d"].year for s in S]); keep = [i for i in range(len(S)) if yr[i] >= 2020]
    rng = np.random.default_rng(3); rows = []; cards = []
    ev_tp, ev_sl = RULES["ev_tgt"] / (RULES["ev_micros"] * USD), RULES["ev_mll"] / (RULES["ev_micros"] * USD)
    for name, ev in E.items():
        ev = [e for e in ev if yr[e[0]] >= 2020]
        if len(ev) < MIN_EV: continue
        Pth = paths(S, ev); y = yr[[e[0] for e in ev]]
        okp = [j for j in range(len(ev)) if Pth[j][0] is not None]
        p_ev = {pt: np.mean([trade(Pth[j][0], ev_tp, ev_sl)[0] > 0 for j in okp if (y[j] <= 2022) == (pt == "IS")]) for pt in ("IS", "OOS")}
        for tp in TPS:
            for L in LS:
                sl = L * tp; T = [trade(Pth[j][0], tp, sl) if Pth[j][0] is not None else None for j in range(len(ev))]
                Tr = [trade(Pth[j][1], tp, sl) if Pth[j][1] is not None else None for j in range(len(ev))]
                for pt, m in (("IS", y <= 2022), ("OOS", y >= 2023)):
                    r = np.array([T[j][0] for j in range(len(ev)) if m[j] and T[j]]); rr = np.array([Tr[j][0] for j in range(len(ev)) if m[j] and Tr[j]])
                    if len(r) < MIN_N: continue
                    wr = (r > 0).mean(); wrr = ((r > 0).mean() + (rr > 0).mean()) / 2
                    base = dict(setup=name, tp=tp, L=L, part=pt, n=len(r), wr=wr, coin=L / (L + 1), wr_rand=wrr, edge=wr - L / (L + 1),
                                avg_pts=r.mean(), t=r.mean() / (r.std(ddof=1) / np.sqrt(len(r))), p_eval=p_ev[pt])
                    rows.append(base)
    D = pd.DataFrame(rows)
    # $ per purchase for the 3 best (tp, L) per setup on IS by avg pts, every MNQ size
    starts = {pt: [i for i in keep if ((yr[i] <= 2022) if pt == "IS" else (yr[i] >= 2023)) and i + RULES["horizon"] < len(S)][::3] for pt in ("IS", "OOS")}
    biz = []
    for name, ev in E.items():
        ev = [e for e in ev if yr[e[0]] >= 2020]; d = D[(D.setup == name) & (D.part == "IS")]
        if not len(d): continue
        Pth = paths(S, ev)
        for _, c in d.sort_values("avg_pts", ascending=False).head(3).iterrows():
            for n in SIZES:
                for mode in ("real", "random"):
                    days = [[] for _ in S]
                    for j, e in enumerate(ev):
                        p = Pth[j][0] if mode == "real" else Pth[j][int(rng.integers(0, 2))]
                        if p is None: continue
                        pts, w = trade(p, c.tp, c.L * c.tp); days[e[0]].append((pts * n * USD, w * n * USD))
                    for pt in ("IS", "OOS"):
                        res = [funded(days, i) for i in starts[pt]]; paid = np.array([r_[0] for r_ in res])
                        pe = D[(D.setup == name) & (D.part == pt) & (D.tp == c.tp) & (D.L == c.L)].p_eval
                        pe = float(pe.iloc[0]) if len(pe) else np.nan
                        biz.append(dict(setup=name, tp=c.tp, L=c.L, mnq=n, mode=mode, part=pt, p_payout=np.mean(paid > 0),
                                        avg_paid=paid.mean(), p_eval=pe, usd_per_81=pe * paid.mean() - RULES["fee"]))
    Bz = pd.DataFrame(biz); D.to_csv(os.path.join(H, prefix + "_edge.csv"), index=False); Bz.to_csv(os.path.join(H, prefix + "_business.csv"), index=False)
    k = ["setup", "tp", "L", "mnq"]; R_ = Bz[Bz["mode"] == "real"]; IS = R_[R_.part == "IS"].sort_values("usd_per_81", ascending=False)
    L_ = [f"{title} - 2020-26, chosen on 2020-22 starts, judged on 2023-26. Rules: {RULES}", "",
          "Top 8 on 2020-22 ($ per $81 eval bought):", IS.head(8).to_string(index=False, float_format=lambda x: f"{x:.2f}"), "",
          "The same 8 on 2023-26 (judged once) next to their random-entry placebo:"]
    for _, c in IS.head(8).iterrows():
        q = lambda m: Bz[(Bz[k] == c[k]).all(axis=1) & (Bz["mode"] == m) & (Bz.part == "OOS")].iloc[0]
        a, b = q("real"), q("random")
        L_.append(f"  {c.setup:15} TP{int(c.tp):2d} L{int(c.L)} {int(c.mnq):2d} MNQ: payout {a.p_payout:4.0%} | paid {a.avg_paid:6.0f} $ | eval {a.p_eval:4.0%} | "
                  f"$ per 81 {a.usd_per_81:+6.0f} | random {b.usd_per_81:+6.0f}")
    O = D[D.part == "OOS"].sort_values("edge", ascending=False)
    L_ += ["", "Raw edge, best 10 on 2023-26 (win rate vs coin line):", O.head(10).to_string(index=False, float_format=lambda x: f"{x:.3f}")]
    open(os.path.join(H, prefix + "_results.txt"), "w").write("\n".join(L_) + "\n"); print("\n".join(L_))


if __name__ == "__main__":
    from dfr_zones import load
    S = load(); B = bias_1h(S); E = setups(S, B); E.update(more_setups(S))
    evaluate(S, E, "hunt2", "Prop Hunt round 2")
