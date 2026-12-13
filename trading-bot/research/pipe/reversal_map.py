"""REVERSAL MAP - start from where each day really turned (its RTH high and low) and ask what was there, instead of
guessing a level and asking whether price turns at it.
For every NQ day (09:30-16:00) we measure where the high and the low sat, in units of the 20-day average range (ADR):
  from the 09:30 open | from the overnight high / low | from yesterday's high / low | from yesterday's close
  from the 09:30-09:45 opening range high / low | the clock time | distance to the nearest 100-point round number
NULL - the same day with its 1-minute moves SHUFFLED inside each 30-minute block (same open, same close, the same
volatility at each time of day - 09:30 stays wild, lunch stays quiet - same overnight and
yesterday levels; only the path is random), 50 shuffles a day. A reversal zone = a bin where real extremes land more
often than in the shuffled days: z >= 3 in BOTH periods (2018-21 and 2022-26) and the same sign. Only then a trade.
    python pipe\\reversal_map.py [NQ|ES]     -> pipe\\out\\reversal_map_<mk>.md
"""
import os, sys, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
from data import load, hm
T0, T1 = hm("09:30"), hm("16:00"); OR1 = hm("09:45"); NSH = 50
BINS = {"open": np.arange(-1.5, 1.51, 0.1), "on": np.arange(-1.0, 1.01, 0.1), "pd": np.arange(-1.0, 1.01, 0.1),
        "pdc": np.arange(-1.5, 1.51, 0.1), "or": np.arange(-1.0, 1.51, 0.1), "time": np.arange(0, 391, 15), "round": np.arange(0, 51, 5)}
LAB = {"open": "from the 09:30 open", "on": "from the overnight high (high) / low (low)", "pd": "from yesterday's RTH high / low",
       "pdc": "from yesterday's close", "or": "beyond the 09:30-09:45 range (+ = outside)", "time": "minutes after 09:30",
       "round": "points to the nearest 100"}
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)


def feats(path_h, path_l, o, onh, onl, pdh, pdl, pdc, orh, orl, adr):
    i_h, i_l = int(np.argmax(path_h)), int(np.argmin(path_l)); hi, lo = path_h[i_h], path_l[i_l]
    rnd = lambda x: abs(x - round(x / 100) * 100)
    return dict(open=((hi - o) / adr, (lo - o) / adr), on=((hi - onh) / adr, (lo - onl) / adr), pd=((hi - pdh) / adr, (lo - pdl) / adr),
                pdc=((hi - pdc) / adr, (lo - pdc) / adr), **{"or": ((hi - orh) / adr, (orl - lo) / adr)}, time=(i_h, i_l), round=(rnd(hi), rnd(lo)))


def main(mk):
    S = load(mk, since="2017-10-01"); rng = np.random.default_rng(4); rows = []; rg = []
    for i in range(1, len(S)):
        s, y = S[i], S[i - 1]; rg.append(y["h"][T0:T1].max() - y["l"][T0:T1].min())
        if len(rg) < 20 or s["d"].year < 2018: continue
        adr = float(np.mean(rg[-20:])); o = s["o"][T0]; c = s["c"][T0:T1]; h = s["h"][T0:T1]; l = s["l"][T0:T1]
        if adr <= 0 or np.ptp(c) == 0: continue
        lv = dict(o=o, onh=s["h"][:T0].max(), onl=s["l"][:T0].min(), pdh=y["h"][T0:T1].max(), pdl=y["l"][T0:T1].min(), pdc=y["c"][T1 - 1],
                  orh=s["h"][T0:OR1].max(), orl=s["l"][T0:OR1].min(), adr=adr)
        real = feats(h, l, **lv)
        # shuffled path: 1-minute close-to-close moves permuted; each bar keeps its own high / low excursion around its close
        d = np.diff(np.r_[o, c]); up, dn = h - c, c - l; sh = []
        for _ in range(NSH):
            p = np.concatenate([k0 + rng.permutation(min(30, len(d) - k0)) for k0 in range(0, len(d), 30)])   # within 30-min blocks
            cc = o + np.cumsum(d[p]); q = p
            hh, ll = cc + up[q], cc - dn[q]
            f = feats(hh, ll, o=o, onh=lv["onh"], onl=lv["onl"], pdh=lv["pdh"], pdl=lv["pdl"], pdc=lv["pdc"],
                      orh=max(o, hh[:OR1 - T0].max()), orl=min(o, ll[:OR1 - T0].min()), adr=adr)
            sh.append(f)
        rows.append((s["d"], real, sh))
    say(f"REVERSAL MAP {mk} | {len(rows)} days {rows[0][0].date()} -> {rows[-1][0].date()} | null: {NSH} shuffled paths a day")
    per = {"2018-21": lambda d: d.year <= 2021, "2022-26": lambda d: d.year >= 2022}
    found = []
    for key, bins in BINS.items():
        for side, j in (("HIGH", 0), ("LOW", 1)):
            res = {}
            for pn, pf in per.items():
                R = [r for r in rows if pf(r[0])]
                real = np.histogram([r[1][key][j] for r in R], bins)[0].astype(float)
                null = np.stack([np.histogram([x[key][j] for x in r[2]], bins)[0] for r in R]).sum(0) / NSH
                sd = np.sqrt(null * (1 - null / max(len(R), 1))) + 1e-9; res[pn] = (real, null, (real - null) / sd, len(R))
            say(f"\n## day {side} {LAB[key]}  (bins of {bins[1] - bins[0]:g}{' ADR' if key in ('open', 'on', 'pd', 'pdc', 'or') else ''})")
            for b in range(len(bins) - 1):
                z1, z2 = res["2018-21"][2][b], res["2022-26"][2][b]
                r1, n1 = res["2018-21"][0][b], res["2018-21"][1][b]; r2, n2 = res["2022-26"][0][b], res["2022-26"][1][b]
                if max(n1, n2) < 5 and max(r1, r2) < 5: continue
                flag = "  <- ZONE" if min(abs(z1), abs(z2)) >= 3 and np.sign(z1) == np.sign(z2) else ""
                if flag: found.append((side, LAB[key], bins[b], bins[b + 1], z1, z2))
                if abs(z1) >= 2 or abs(z2) >= 2 or flag:
                    say(f"   {bins[b]:+6.2f} .. {bins[b + 1]:+6.2f}: 2018-21 {int(r1):4d} vs {n1:6.1f} (z {z1:+5.1f}) | 2022-26 {int(r2):4d} vs {n2:6.1f} (z {z2:+5.1f}){flag}")
    say(f"\n## ZONES (z >= 3 in both periods, same sign): {len(found)}")
    for side, lab, a, b, z1, z2 in found: say(f"   day {side} {lab} {a:+.2f} .. {b:+.2f}: z {z1:+.1f} / {z2:+.1f}  ({'more' if z1 > 0 else 'fewer'} extremes than a random path)")
    os.makedirs(os.path.join(H, "out"), exist_ok=True)
    open(os.path.join(H, "out", f"reversal_map_{mk}.md"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "NQ")
