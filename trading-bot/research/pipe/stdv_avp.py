"""STDV x AVP PIERCE - the user's STDV session indicator (TradingView "STDV session V1.12": implied-vol bands around a
session open, +/- 0.5 / 1 / 2 SD, day count 252 or 365) combined with AVP Pierce (prop rounds 31-38: first touch of an AVP
zone, pierced within 30 min -> limit at the far edge against the pierce, stop 0.4 S, target 1.5 x, 90 min; windows
09:45-10:05 and 11:00-13:00). Expected move EM = open x IV / 100 x sqrt(1 / D).
VARIANTS, written before the run (anchor: NY 09:30 open or the 18:00 open | D 252 / 365 | IV: the indicator's fixed 23 %
or the VXN's previous close = 8 settings), each with:
  CONF c x L   take the pierce only if its entry (the zone's far edge) is within c x EM of an SD level: c 0.05 / 0.10 / 0.20,
               levels 0.5 / 1 / 2 / all  (12)
  OUT k        take it only if the fade comes from beyond k SD on its side (short above +k, long below -k): k 0.5 / 1  (2)
  TGT          the base trade, but the target = the nearest SD level toward the anchor (if nearer than 1.5 x stop)  (1)
  = 15 x 8 = 120 variants + the base book. Measured in R (1 R = the stop), cost 0.5 pt.
TWO SPLITS (both): choose on 2011-22, judge 2023-26 | choose 2023-24, judge 2025-26 (the original AVP Pierce split).
NULL for a filter: random subsets of the base trades of the same size; the family max over all 120 -> the bar on avg R.
ALIVE = the chosen variant's avg R on its choose years above that bar, and on its judge years above the base book and > 0.
    python pipe\\stdv_avp.py     -> pipe\\out\\stdv_avp.md
"""
import os, sys, itertools, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__))
for q in ("prop", "dfr", "loop"): sys.path.insert(0, os.path.join(H, "..", q))
import avp10, avp_engine as E, avp_engine2 as E2, avp_proof as P
from avp10 import zones, J
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)


def vxn():
    try:
        V = pd.read_csv(os.path.join(os.path.expanduser(os.environ.get("EDGE_DATA", "~/edge-data")), "vxn.csv"))
        V.index = pd.to_datetime(V["DATE"], format="%m/%d/%Y"); return V["CLOSE"].astype(float).sort_index()
    except Exception: return None


def base_trades(S):
    p = P.BASE; rows = []; V = vxn()
    for i in range(6, len(S)):
        s = S[i]; y = s["d"].year
        if y < 2011: continue
        Z, Sd = zones(s)
        for zs, win in P.V1:
            st = P.setup(s, Z, E.SETS[zs], win, p["pierce"], p["through"])
            if not st: continue
            k, far, side = st[:3]; sl = p["stop"] * Sd; end = min(k + p["hold"], P.EXITMAX)
            iv = float(V[V.index < s["d"]].iloc[-1]) if V is not None and (V.index < s["d"]).any() else np.nan
            rows.append(dict(i=i, d=s["d"], year=y, k=k, far=far, side=side, sl=sl, end=end, iv=iv,
                             o930=float(s["o"][J(9, 30)]), o18=float(s["o"][0]),
                             R=P.sim(s, k, far, side, sl, p["tgt"] * sl, end, p["cost"], 0.0)))
    return pd.DataFrame(rows)


def variants(T, S):
    out = {}
    for anc, D, ivs in itertools.product(("NY", "18:00"), (252, 365), ("23%", "VXN")):
        a = T.o930 if anc == "NY" else T.o18; iv = 23.0 if ivs == "23%" else T.iv
        em = a * iv / 100 * np.sqrt(1 / D); z = (T.far - a) / em; tag = f"{anc} {D} {ivs}"
        lv = {"0.5": [0.5], "1": [1.0], "2": [2.0], "all": [0.5, 1.0, 2.0]}
        for c, (ln, L) in itertools.product((0.05, 0.10, 0.20), lv.items()):
            dist = np.min([np.minimum(np.abs(z - x), np.abs(z + x)) for x in L], axis=0)
            out[f"CONF {c:.2f} x {ln:3s} | {tag}"] = np.asarray(dist <= c)
        for kk in (0.5, 1.0): out[f"OUT {kk} SD     | {tag}"] = np.asarray((-T.side * z) >= kk)     # short (side -1) from above +k
        R2 = []
        for r, zz, e_ in zip(T.itertuples(), z.values, em.values):                       # target = nearest SD level toward the anchor
            s = S[int(r.i)]; levels = np.array([-2, -1, -.5, 0, .5, 1, 2]) * e_ + (r.o930 if anc == "NY" else r.o18)
            toward = levels[(levels - r.far) * r.side > 0]; tp = 1.5 * r.sl
            if len(toward) and np.isfinite(e_): tp = min(tp, float(np.min(np.abs(toward - r.far))))
            R2.append(P.sim(s, int(r.k), r.far, int(r.side), r.sl, max(tp, 0.25), int(r.end), 0.5, 0.0))
        out[f"TGT nearest SD | {tag}"] = np.array(R2)
    return out


def main():
    S = E2.load("NQ"); T = base_trades(S); V = variants(T, S); rng = np.random.default_rng(6)
    yr = T.year.values; R = T.R.values
    say(f"STDV x AVP PIERCE | base book {len(T)} trades {T.d.min().date()} -> {T.d.max().date()} | R per trade (1 R = the stop), cost 0.5 pt")
    for name, (c0, c1, j0, j1) in (("choose 2011-22 -> judge 2023-26", (2011, 2022, 2023, 2026)), ("choose 2023-24 -> judge 2025-26", (2023, 2024, 2025, 2026))):
        ch, ju = (yr >= c0) & (yr <= c1), (yr >= j0) & (yr <= j1)
        def cell(x):
            if len(x) < 10: return f"n {len(x):4d}", -9.0
            return f"n {len(x):4d} {x.mean():+.3f}R t {x.mean() / x.std(ddof=1) * np.sqrt(len(x)):+4.1f} win {100 * (x > 0).mean():3.0f}%", float(x.mean())
        bc, bm = cell(R[ch]); bj, bjm = cell(R[ju])
        say(f"\n## {name} | BASE: choose {bc} | judge {bj}")
        rows, nulls = [], []
        for vn, v in V.items():
            if v.dtype == bool: xc, xj = R[ch & v], R[ju & v]
            else: xc, xj = v[ch], v[ju]
            sc, mc = cell(xc); sj, mj = cell(xj); rows.append((vn, mc, mj, sc, sj))
            if v.dtype == bool and (ch & v).sum() >= 10:
                m = (ch & v).sum(); pool = R[ch]; nulls.append([rng.choice(pool, m, replace=False).mean() for _ in range(200)])
        bar = float(np.percentile(np.max(np.array(nulls), 0), 95)) if nulls else 9
        for vn, mc, mj, sc, sj in sorted(rows, key=lambda r: -r[1])[:12]: say(f"   {vn:32s} choose {sc} | judge {sj}")
        best = max(rows, key=lambda r: r[1]); ok = best[1] > bar and best[2] > max(bjm, 0)
        say(f"   VERDICT: chosen {best[0]} - choose {best[1]:+.3f}R vs random-subset family bar {bar:+.3f}R; judge {best[2]:+.3f}R vs base {bjm:+.3f}R -> {'ALIVE' if ok else 'DEAD'}")
    os.makedirs(os.path.join(H, "out"), exist_ok=True); open(os.path.join(H, "out", "stdv_avp.md"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")


if __name__ == "__main__":
    main()
