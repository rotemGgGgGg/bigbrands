"""AVP 'learn it' (user idea, 06.12.2026). AVP zones (any, previous 5 sessions, allo/avp_port zones, real NQ volume).
Windows (New York): london 03:00-04:30 (= 10:00-11:30 Israel) | ny 09:30-16:00 | asia 20:00-00:00. The first touch of a
zone inside the window; price came from BELOW (mirror from above). From the touch we watch for up to 3 hours:
  REJECT  price falls D pts below its high since the touch (D = 100 user, also 50 / 75) before any 5-min close above
          the zone. Swing = that high -> the running low. SHORT limit at the value-area HIGH of the swing (1-min volume
          profile, refreshed every 5 min). Alternative: if price keeps falling, a limit at the swing POC when the POC sits
          in the lower half (0-0.5) of the swing - whichever is touched first.
          Stop: the swing high +2 (or fixed 40). Target: +20 / +40 / the swing low / 1R.
  BREAK   a 5-min close ABOVE the zone first -> wait for a 1-min pullback to the zone top -> LONG there, or at the 0.5 of
          the breakout leg (touch low -> high before the pullback) / its POC. Stop: under the zone -2 (or fixed 20 / 40).
          Target: +20 / +40 / 1R / 2R.
Chosen on 2023-24, judged once on 2025-26, next to the random side.
    python prop\\avp_learn.py     (~15-30 min)  -> prop\\avp_learn_results.txt
"""
import os, sys, itertools, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr")); sys.path.insert(0, H)
from hunt2 import paths, trade, COST
from avp_touch import zones, bars5
from asia_fib import value_area
from poc import poc
J = lambda hh, mm: (hh * 60 + mm - 18 * 60) % 1440
WIN = {"london 03:00-04:30": (J(3, 0), J(4, 30)), "ny 09:30-16:00": (J(9, 30), J(16, 0)), "asia 20:00-00:00": (J(20, 0), J(0, 0))}
LOOK = 180


def zones_for(S, i):
    B = [bars5(S[j]) for j in range(i - 5, i)]
    return zones(np.concatenate([b[0] for b in B]), np.concatenate([b[1] for b in B]), np.concatenate([b[2] for b in B]))


def day(S, i, w, D, Z):
    """-> list of dicts: kind (reject_va / reject_poc / break_top / break_fib), i, k, side, px, stop distance, swing info"""
    s = S[i]; h, l, c, v = s["h"], s["l"], s["c"], np.maximum(s["v"], 1); a, b = WIN[w]; out = []
    for bot, top in Z:
        for d in (1, -1):                                               # d = 1: came from below (expect a drop)
            near, far = (bot, top) if d == 1 else (top, bot)
            if (c[a - 1] >= near) if d == 1 else (c[a - 1] <= near): continue
            t = np.nonzero((h[a:b] >= near) if d == 1 else (l[a:b] <= near))[0]
            if not len(t): continue
            t0 = a + t[0]; end = min(t0 + LOOK, 1379); ext = h[t0] if d == 1 else l[t0]; kind = None
            for m in range(t0, end):
                ext = max(ext, h[m]) if d == 1 else min(ext, l[m])
                if m % 5 == 4 and ((c[m] > far) if d == 1 else (c[m] < far)): kind = ("break", m); break
                if (l[m] <= ext - D) if d == 1 else (h[m] >= ext + D): kind = ("reject", m); break
            if kind is None: continue
            if kind[0] == "reject":
                m0 = kind[1]; i_ext = t0 + int(np.argmax(h[t0:m0 + 1]) if d == 1 else np.argmin(l[t0:m0 + 1]))
                for q in range(m0 + 1, end, 5):
                    hi, lo = (ext, l[i_ext:q].min()) if d == 1 else (h[i_ext:q].max(), ext); sw = hi - lo
                    vah, val = value_area(h[i_ext:q], l[i_ext:q], v[i_ext:q]); pc = poc(h[i_ext:q], l[i_ext:q], v[i_ext:q])
                    lev = [("reject_va", vah if d == 1 else val)]
                    if pc is not None and ((pc - lo) / sw <= 0.5 if d == 1 else (hi - pc) / sw <= 0.5): lev.append(("reject_poc", pc))
                    seg_h, seg_l = h[q:q + 5], l[q:q + 5]; got = None
                    for j in range(len(seg_h)):
                        for name, e in lev:
                            if (seg_h[j] >= e) if d == 1 else (seg_l[j] <= e): got = (name, q + j, e); break
                        if got: break
                    if got:
                        name, k, e = got; out.append(dict(kind=name, i=i, k=k, side=-d, px=float(e), stop=float(abs(ext - e) + 2), swing=float(abs(e - (lo if d == 1 else hi))))); break
            else:
                m0 = kind[1]; leg_lo = l[t0:m0 + 1].min() if d == 1 else h[t0:m0 + 1].max()
                for m in range(m0 + 1, end):
                    if (l[m] <= far) if d == 1 else (h[m] >= far):
                        out.append(dict(kind="break_top", i=i, k=m, side=d, px=float(far), stop=float(abs(far - near) + 2), swing=0.0))
                        break
                    if m > m0 + 1:
                        lx = h[m0:m].max() if d == 1 else l[m0:m].min(); f5 = (lx + leg_lo) / 2
                        if ((f5 > far and l[m] <= f5) if d == 1 else (f5 < far and h[m] >= f5)):
                            out.append(dict(kind="break_fib", i=i, k=m, side=d, px=float(f5), stop=float(abs(f5 - near) + 2), swing=0.0)); break
    return out


def score(S, rows, yr, stop, tgt):
    if len(rows) < 20: return None
    ev = [(r["i"], r["k"], r["side"], r["px"], True) for r in rows]; P = paths(S, ev); res = {}
    for per, (y0, y1) in (("is", (2023, 2024)), ("oos", (2025, 2026))):
        out, opp, lw = [], [], []
        for r, p in zip(rows, P):
            if p[0] is None or not y0 <= yr[r["i"]] <= y1: continue
            sl = r["stop"] if stop == "structure" else float(stop)
            tp = {"1R": sl, "2R": 2 * sl, "swing": r["swing"]}.get(tgt, None) or float(tgt)
            if tp < 3 or sl < 3: continue
            out.append(trade(p[0], tp, sl)[0]); opp.append(trade(p[1], tp, sl)[0]); lw.append((sl + COST) / (tp - COST))
        res[per] = (len(out), np.mean(np.array(out) > 0) if out else np.nan, np.mean(out) if out else np.nan, (np.mean(out) + np.mean(opp)) / 2 if out else np.nan, np.median(lw) if lw else np.nan)
    return res


if __name__ == "__main__":
    from dfr_zones import load
    S = load(); yr = np.array([s["d"].year for s in S]); idx = [i for i in range(5, len(S)) if yr[i] >= 2023]
    ZZ = {i: zones_for(S, i) for i in idx}; rows = []
    for w, D in itertools.product(WIN, (50, 75, 100)):
        R = [t for i in idx for t in day(S, i, w, D, ZZ[i])]
        for kind in ("reject_va", "reject_poc", "break_top", "break_fib"):
            Rk = [r for r in R if r["kind"] == kind]
            for stop, tgt in itertools.product(("structure", 20, 40), (20, 40, "1R", "2R", "swing")):
                if tgt == "swing" and not kind.startswith("reject"): continue
                sc = score(S, Rk, yr, stop, tgt)
                if not sc or sc["is"][0] < 20: continue
                rows.append(dict(kind=kind, var=f"{w}, D {D}, {kind}, stop {stop}, target {tgt}", **{f"{p}_{x}": sc[p][j] for p in ("is", "oos") for j, x in enumerate(("n", "win", "avg", "rnd", "loss"))}))
    Dd = pd.DataFrame(rows); Dd.to_csv(os.path.join(H, "avp_learn_grid.csv"), index=False)
    L_ = ["AVP learn - reject (VAH / POC) or break (retest) - NQ 2023-26 (chosen on 2023-24, judged on 2025-26; pts per trade after cost)", ""]
    for kind, g in Dd.groupby("kind"):
        pos = g[g.is_avg > 0]
        L_ += [f"=== {kind}: {len(g)} variants, positive on 2023-24 {len(pos)}, of those positive on 2025-26 {(pos.oos_avg > 0).mean() if len(pos) else float('nan'):.0%} (noise = 50%)",
               f"{'variant':66} {'win 23-24':>9} {'win 25-26':>9} {'1 loss =':>9} {'avg 23-24':>9} {'avg 25-26':>9} {'rnd 25-26':>9} {'n 25-26':>7}"]
        for _, r in g.sort_values("is_avg", ascending=False).head(6).iterrows():
            L_.append(f"{r['var']:66} {r.is_win:9.1%} {r.oos_win:9.1%} {f'{r.oos_loss:.1f} wins':>9} {r.is_avg:+9.2f} {r.oos_avg:+9.2f} {r.oos_rnd:+9.2f} {int(r.oos_n):7d}")
        L_.append("")
    open(os.path.join(H, "avp_learn_results.txt"), "w").write("\n".join(L_) + "\n"); print("\n".join(L_))
