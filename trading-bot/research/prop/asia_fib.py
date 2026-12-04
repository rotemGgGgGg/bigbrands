"""Asia fib + value area (user idea, 05.12.2026) - my coding, unclear parts as variants.
At 10:00 Israel = 03:00 New York (London):
  Asia range  20:00-00:00 NY (also tried 18:00-00:00); R = high - low
  fib zones   SHORT zone = the upper band 0.665-0.775 of R above the low (= 0.225-0.335 down from the high)
              LONG  zone = the lower band 0.225-0.335 of R above the low; 0.5 = the middle
  value area  fixed-range volume profile of the Asia range (1-min bars, 100 rows), 70% value area -> VAH / VAL
  entry       SHORT at the VAH if the VAH sits in the short zone, else at the zone's inner edge (0.665);
              LONG at the VAL if it sits in the long zone, else at 0.335. Limit, first touch 03:00-12:00 NY, both sides allowed
  AVP filter  (variant) only if an AVP zone (allo/avp_port zones: previous 1 or 5 sessions) is within 5 pts of the entry
  exits       structural: target the 0.5, stop 2 pts beyond the Asia high / low;  fixed: +10/-40, +20/-60, +20/-100
Controls: 'no VA' = always enter at the zone edge; random side. Chosen on 2023-24, judged on 2025-26.
    python prop\\asia_fib.py     (~5-10 min)  -> prop\\asia_fib_results.txt
"""
import os, sys, itertools, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr")); sys.path.insert(0, H)
from hunt2 import paths, trade, COST
from avp_touch import zones, bars5
J = lambda hh, mm: (hh * 60 + mm - 18 * 60) % 1440
FIXED = ((10, 40), (20, 60), (20, 100))


def value_area(h, l, v, rows=100, pct=0.70):
    lo, hi = l.min(), h.max(); rh = (hi - lo) / rows
    if rh <= 0: return hi, lo
    a = np.clip(((l - lo) / rh).astype(int), 0, rows - 1); b = np.clip(((h - lo) / rh).astype(int), 0, rows - 1)
    per = v / (b - a + 1); prof = np.zeros(rows + 1); np.add.at(prof, a, per); np.add.at(prof, b + 1, -per); prof = np.cumsum(prof)[:rows]
    p = int(np.argmax(prof)); i0 = i1 = p; tot = prof[p]; need = pct * prof.sum()
    while tot < need and (i0 > 0 or i1 < rows - 1):
        up = prof[i1 + 1] if i1 < rows - 1 else -1; dn = prof[i0 - 1] if i0 > 0 else -1
        if up >= dn: i1 += 1; tot += up
        else: i0 -= 1; tot += dn
    return lo + (i1 + 1) * rh, lo + i0 * rh


def setups(S, asia, use_va, avp_n):
    out = []
    for i in range(6, len(S)):
        s = S[i]
        if s["d"].year < 2023: continue
        a0 = J(*asia); a1 = J(0, 0); h, l, v = s["h"], s["l"], np.maximum(s["v"], 1)
        ah, al = h[a0:a1].max(), l[a0:a1].min(); R = ah - al
        if R < 10: continue
        vah, val = value_area(h[a0:a1], l[a0:a1], v[a0:a1])
        sz, lz = (al + 0.665 * R, al + 0.775 * R), (al + 0.225 * R, al + 0.335 * R)
        es = vah if (use_va and sz[0] <= vah <= sz[1]) else sz[0]; el = val if (use_va and lz[0] <= val <= lz[1]) else lz[1]
        Z = None
        if avp_n:
            B = [bars5(S[j]) for j in range(i - avp_n, i)]
            Z = zones(np.concatenate([b[0] for b in B]), np.concatenate([b[1] for b in B]), np.concatenate([b[2] for b in B]))
        for side, e in ((-1, es), (1, el)):
            if Z is not None and not any(z[0] - 5 <= e <= z[1] + 5 for z in Z): continue
            k0, k1 = J(3, 0), J(12, 0)
            if (side == -1 and s["c"][k0 - 1] >= e) or (side == 1 and s["c"][k0 - 1] <= e): continue      # must come TO the level
            hit = np.nonzero((h[k0:k1] >= e) if side == -1 else (l[k0:k1] <= e))[0]
            if len(hit): out.append(dict(i=i, k=k0 + hit[0], side=side, px=float(e), tp=abs(e - (al + ah) / 2), sl=(ah + 2 - e) if side == -1 else (e - al + 2)))
    return out


def score(S, rows, yr, ex):
    if not rows: return {}
    ev = [(r["i"], r["k"], r["side"], r["px"], True) for r in rows]; P = paths(S, ev); res = {}
    for per, (y0, y1) in (("is", (2023, 2024)), ("oos", (2025, 2026))):
        r, o, lw = [], [], []
        for row, p in zip(rows, P):
            if p[0] is None or not y0 <= yr[row["i"]] <= y1: continue
            tp, sl = (row["tp"], row["sl"]) if ex == "struct" else ex
            if tp < 2: continue
            r.append(trade(p[0], tp, sl)[0]); o.append(trade(p[1], tp, sl)[0]); lw.append((sl + COST) / max(tp - COST, 0.5))
        res[per] = (len(r), np.mean(np.array(r) > 0) if r else np.nan, np.mean(r) if r else np.nan, (np.mean(r) + np.mean(o)) / 2 if r else np.nan, np.median(lw) if lw else np.nan)
    return res


if __name__ == "__main__":
    from dfr_zones import load
    S = load(); yr = np.array([s["d"].year for s in S]); rows = []
    for asia, use_va, avp_n in itertools.product(((20, 0), (18, 0)), (True, False), (0, 1, 5)):
        R = setups(S, asia, use_va, avp_n)
        for ex in ("struct",) + FIXED:
            sc = score(S, R, yr, ex)
            if not sc or sc["is"][0] < 20: continue
            rows.append(dict(asia=f"{asia[0]}:00", va="VA" if use_va else "no VA", avp={0: "-", 1: "AVP 1 day", 5: "AVP 5 days"}[avp_n],
                             exit="target 0.5 / stop beyond Asia" if ex == "struct" else f"+{ex[0]}/-{ex[1]}", is_n=sc["is"][0], is_win=sc["is"][1], is_avg=sc["is"][2],
                             n=sc["oos"][0], win=sc["oos"][1], avg=sc["oos"][2], rnd=sc["oos"][3], loss=sc["oos"][4]))
    D = pd.DataFrame(rows).sort_values("is_avg", ascending=False); D.to_csv(os.path.join(H, "asia_fib_grid.csv"), index=False)
    L_ = ["Asia fib + value area - NQ 2023-26 (chosen on 2023-24, judged on 2025-26; pts per trade after cost)", "",
          f"{'variant':62} {'win 23-24':>9} {'win 25-26':>9} {'1 loss =':>9} {'avg 23-24':>9} {'avg 25-26':>9} {'rnd 25-26':>9} {'n 25-26':>7}"]
    for _, r in D.head(12).iterrows():
        L_.append(f"{'Asia ' + r.asia + ', ' + r.va + ', ' + r.avp + ', ' + r.exit:62} {r.is_win:9.1%} {r.win:9.1%} {f'{r.loss:.1f} wins':>9} {r.is_avg:+9.2f} {r.avg:+9.2f} {r.rnd:+9.2f} {int(r.n):7d}")
    pos = D[D.is_avg > 0]
    L_ += ["", f"{len(D)} variants; positive on 2023-24: {len(pos)}, of those positive on 2025-26: {(pos.avg > 0).mean() if len(pos) else float('nan'):.0%} (noise = 50%)"]
    va = D.pivot_table(index=["asia", "avp", "exit"], columns="va", values="avg")
    if {"VA", "no VA"} <= set(va.columns): L_.append(f"VA vs no-VA on 2025-26: the value area helps in {(va['VA'] > va['no VA']).mean():.0%} of matched variants")
    open(os.path.join(H, "asia_fib_results.txt"), "w").write("\n".join(L_) + "\n"); print("\n".join(L_))
