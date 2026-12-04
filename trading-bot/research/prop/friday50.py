"""Friday 50% study (user idea, 04.12.2026). Every day at two check times - London 03:00 NY and the New York open 09:30 -
take the weekly range and its middle (0.5):
  W0 = the CURRENT week so far (Sunday 18:00 -> the check minute), W1 = the PREVIOUS full week.
Price is below or above the 0.5. Questions, Friday next to Monday-Thursday (the baseline):
  reach     does price touch the 0.5 between the check and 16:00?
  to50 kN   trade toward the 0.5 at the check: target = the 0.5, stop = N x that distance (one loss = N wins)
  touch     after the first touch of the 0.5 (after the check): does price REJECT it (moves back 10% of the weekly range
            first) or go THROUGH it (10% beyond first)?  split by: came from below / above, touched before the check or not
2023-26 data, with 2023-24 and 2025-26 shown apart (a real effect shows in both).
    python prop\\friday50.py     (~2 min)  -> prop\\friday50_results.txt
"""
import os, sys, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr"))
J = lambda hh, mm: (hh * 60 + mm - 18 * 60) % 1440
CHECK = {"london 03:00": J(3, 0), "ny 09:30": J(9, 30)}; END = J(16, 0); Y0 = 2023


def rows(S):
    out = []; wd = [s["d"].weekday() for s in S]
    for i, s in enumerate(S):
        if s["d"].year < Y0 or wd[i] > 4: continue
        j = i                                                   # start of this week = the most recent Monday session
        while j > 0 and wd[j] > 0 and wd[j - 1] < wd[j]: j -= 1
        pw = [k for k in range(max(0, j - 7), j) if S[k]["d"] < S[j]["d"] and (S[j]["d"] - S[k]["d"]).days <= 7]
        h, l, c = s["h"], s["l"], s["c"]
        for name, k in CHECK.items():
            px = c[k - 1]
            W0h = max([S[m]["h"].max() for m in range(j, i)] + [h[:k].max()]); W0l = min([S[m]["l"].min() for m in range(j, i)] + [l[:k].min()])
            levels = {"W0": (W0h, W0l)}
            if pw: levels["W1"] = (max(S[m]["h"].max() for m in pw), min(S[m]["l"].min() for m in pw))
            for lv, (hi, lo) in levels.items():
                rg = hi - lo; mid = (hi + lo) / 2
                if rg <= 0: continue
                below = px < mid; dist = abs(px - mid); pre = bool(((l[:k] <= mid) & (h[:k] >= mid)).any())
                seg_h, seg_l = h[k:END], l[k:END]
                hit = np.nonzero((seg_l <= mid) & (seg_h >= mid))[0]; reach = len(hit) > 0
                r = dict(y=s["d"].year, wd=wd[i], check=name, lvl=lv, below=below, dist=dist / rg, pre=pre, reach=reach)
                d = 1 if below else -1                          # trade toward the 0.5
                fav = np.maximum.accumulate((seg_h - px) if d == 1 else (px - seg_l)); adv = np.maximum.accumulate((px - seg_l) if d == 1 else (seg_h - px))
                for N in (1, 2, 3, 5):
                    ia = np.argmax(adv >= N * dist) if (adv >= N * dist).any() else 10**9; ib = np.argmax(fav >= dist) if (fav >= dist).any() else 10**9
                    r[f"to50_k{N}"] = ib < ia if dist > 0 else np.nan
                if reach:                                       # reaction after the first touch
                    t = k + hit[0]; X = 0.10 * rg; up_from = 1 if below else -1   # came from below -> 'through' = up
                    hh, ll = h[t + 1:END], l[t + 1:END]
                    thr = np.nonzero((hh >= mid + X) if up_from == 1 else (ll <= mid - X))[0]; rej = np.nonzero((ll <= mid - X) if up_from == 1 else (hh >= mid + X))[0]
                    a, b = (thr[0] if len(thr) else 10**9), (rej[0] if len(rej) else 10**9)
                    r["touch"] = "through" if a < b else ("reject" if b < a else "none")
                out.append(r)
    return pd.DataFrame(out)


if __name__ == "__main__":
    from dfr_zones import load, SYMBOL
    S = load(); D = rows(S); L_ = [f"Friday 50% - {SYMBOL}, {len(D[D.wd == 4]) // 4} Fridays-ish, 2023-26 (Fri vs Mon-Thu)", ""]
    D["day"] = np.where(D.wd == 4, "Fri", "Mon-Thu")
    for (ck, lv), g in D.groupby(["check", "lvl"]):
        L_.append(f"=== {ck} | {lv} ({'current week so far' if lv == 'W0' else 'previous week'})")
        for day in ("Fri", "Mon-Thu"):
            x = g[g.day == day]
            for per, m in (("2023-24", x.y <= 2024), ("2025-26", x.y >= 2025)):
                z = x[m]
                if len(z) < 20: continue
                to = " ".join(f"k{N} {z[f'to50_k{N}'].mean():.0%}(coin {N / (N + 1):.0%})" for N in (1, 2, 3, 5))
                tz = z[z.reach]; tt = tz.touch.value_counts(normalize=True)
                L_.append(f"  {day:7} {per}: n {len(z):4d} | reach 0.5 {z.reach.mean():5.1%} | to-0.5 trade win: {to} | "
                          f"after touch: reject {tt.get('reject', 0):.0%} through {tt.get('through', 0):.0%}")
        f = g[(g.day == "Fri") & g.reach]
        for (b, pre), z in f.groupby(["below", "pre"]):
            tt = z.touch.value_counts(normalize=True)
            L_.append(f"    Fri, price {'below' if b else 'above'} the 0.5, {'touched before the check' if pre else 'not touched before'}: "
                      f"n {len(z):3d} | reject {tt.get('reject', 0):.0%} through {tt.get('through', 0):.0%}")
        L_.append("")
    open(os.path.join(H, f"friday50_results{'' if SYMBOL == 'NQ' else '_' + SYMBOL}.txt"), "w").write("\n".join(L_) + "\n"); print("\n".join(L_))
