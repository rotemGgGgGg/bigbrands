"""Do NQ prices react at the rebuilt QQQ option levels? Aug-Nov 2026 screen (4 months: a first look, not proof).

Levels per day (avp_gex.levels, IV 0.22, mapped to NQ with RATIO): put wall, call wall, gamma flip (<=7d expiries).
Each level becomes a zone +/- H. Signal = the AVP mechanic (pop into the zone, opposing candle closes back out),
5m RTH, stop far side + 2 ticks, target T x R, flat 16:00, cost 1 pt. Variants:
  gex    : option levels only
  combo  : option levels that sit within 60 pt of the blue zone (previous close)  ("confluence")
  blue   : blue zone only (for comparison)
Placebo: the same levels shifted by a random +/-150..600 pt each day (200 runs).

    python allo/avp_gex_test.py
"""
import numpy as np, pandas as pd
import avp_bt2 as bt, avp_gex as gx

H, T, RATIO = 30, 2.0, gx.RATIO


def day_trades(s, zones):
    a, b = bt.WIN["RTH"][0] // 5, bt.WIN["RTH"][1] // 5
    cands = sorted((i, d, e, st, zi) for zi, (lo, hi) in enumerate(zones) for (i, d, e, st) in bt.signals(s, lo, hi, a, b))
    used = set(); free = 0; out = []
    for i, d, e, st, zi in cands:
        if i < free or zi in used: continue
        R = abs(e - st); tp = e + d * T * R; res = None; end = bt.WIN["RTH"][1]
        for j in range((i + 1) * 5, end):
            if (d == -1 and s["h1"][j] >= st) or (d == 1 and s["l1"][j] <= st): res = -1.0; break
            if (d == -1 and s["l1"][j] <= tp) or (d == 1 and s["h1"][j] >= tp): res = T; break
        if res is None: j = end - 1; res = d * (s["c1"][j] - e) / R
        out.append(res - 1.0 / R); used.add(zi); free = j // 5 + 1
    return out


def stat(r):
    r = np.array(r); return (len(r), r.mean() if len(r) else np.nan,
                            r.mean() / r.std(ddof=1) * np.sqrt(len(r)) if len(r) > 2 else np.nan)


if __name__ == "__main__":
    S = [s for s in bt.sessions() if pd.Timestamp("2026-08-01") <= s["d"] <= pd.Timestamp("2026-11-27")]
    print(f"{len(S)} sessions {S[0]['d'].date()} .. {S[-1]['d'].date()}", flush=True)
    lv = {}
    for s in S:
        try:
            _, res = gx.levels(str(s["d"].date()), 0.22); r = res.get("<=7d") or res.get("all")
            lv[s["d"]] = [x * RATIO for x in [r["put"], r["call"]] + list(r["flips"][:1])]
        except SystemExit: pass
    print(f"levels for {len(lv)} days", flush=True)
    def zs(s, kind, shift=0.0):
        blue = s["closes"][0]; L = [x + shift for x in lv.get(s["d"], [])]
        if kind == "gex": return [(x - H, x + H) for x in L]
        if kind == "combo": return [(x + shift - H, x + shift + H) for x in lv.get(s["d"], []) if abs(x - blue) <= 60]
        return [(blue + shift - H, blue + shift + H)]
    rng = np.random.default_rng(7)
    for kind in ("gex", "combo", "blue"):
        real = sum((day_trades(s, zs(s, kind)) for s in S if s["d"] in lv), [])
        n, m, t = stat(real); pl = []
        for k in range(200):
            r = []
            for s in S:
                if s["d"] not in lv: continue
                off = rng.choice([-1, 1]) * rng.uniform(150, 600); r += day_trades(s, zs(s, kind, off))
            pl.append(np.mean(r) if r else np.nan)
        pl = np.array(pl); p = (np.sum(pl >= m) + 1) / (np.sum(~np.isnan(pl)) + 1)
        print(f"{kind:6} trades {n:4d}  avg {m:+.3f}R  t {t:5.2f}  | placebo mean {np.nanmean(pl):+.3f}R  p = {p:.3f}")
