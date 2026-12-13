"""REVERSAL VOLUME - reversal_map found that NQ's daily highs and lows sit where a random path would put them (no level
attracts them). Next question: HOW does the day turn - on a volume climax? At the real day high / low: the volume of
that minute and of the 5 minutes around it vs normal for that time of day (20-day median), and the speed into it (last
5 minutes' move / ADR). NULL - the day shuffled inside 30-minute blocks with each minute's move, high / low excursion AND
volume kept together (a big move keeps its big volume), 50 times: so "extremes come with volume because big moves do"
is in the null too. A real climax = real above null with z >= 3 in 2018-21 AND 2022-26.
    python pipe\\reversal_vol.py [NQ|ES]     -> pipe\\out\\reversal_vol_<mk>.md
"""
import os, sys, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
from data import load, hm
T0, T1 = hm("09:30"), hm("16:00"); NSH = 50
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)


def at_ext(h, l, c, v, norm, adr):
    out = {}
    for side, i in (("HIGH", int(np.argmax(h))), ("LOW", int(np.argmin(l)))):
        a, b = max(0, i - 2), min(len(v), i + 3)
        out[side] = (v[i] / norm[i], v[a:b].sum() / norm[a:b].sum(), abs(c[i] - c[max(0, i - 5)]) / adr)
    return out


def main(mk):
    S = load(mk, since="2017-10-01"); rng = np.random.default_rng(6); hist, rg, res = [], [], []
    for i in range(1, len(S)):
        s, y = S[i], S[i - 1]; rg.append(y["h"][T0:T1].max() - y["l"][T0:T1].min()); v = s["v"][T0:T1].astype(float)
        if len(hist) >= 20 and len(rg) >= 20 and s["d"].year >= 2018 and v.sum() > 0:
            norm = np.maximum(np.median(np.stack(hist[-20:]), 0), 1.0); adr = float(np.mean(rg[-20:]))
            o = s["o"][T0]; c = s["c"][T0:T1]; h = s["h"][T0:T1]; l = s["l"][T0:T1]
            real = at_ext(h, l, c, v, norm, adr); d = np.diff(np.r_[o, c]); up, dn = h - c, c - l; null = []
            for _ in range(NSH):
                p = np.concatenate([k0 + rng.permutation(min(30, len(d) - k0)) for k0 in range(0, len(d), 30)])
                cc = o + np.cumsum(d[p]); null.append(at_ext(cc + up[p], cc - dn[p], cc, v[p], norm, adr))
            res.append((s["d"], real, null))
        if v.sum() > 0: hist.append(v)
    say(f"REVERSAL VOLUME {mk} | {len(res)} days {res[0][0].date()} -> {res[-1][0].date()} | null {NSH} block-shuffled days (move + volume kept together)")
    names = ("volume of the extreme minute / normal", "volume of the 5 minutes around it / normal", "move of the last 5 minutes / ADR")
    for side in ("HIGH", "LOW"):
        for j, nm in enumerate(names):
            line = []
            ok = True; zs = []
            for pn, pf in (("2018-21", lambda d: d.year <= 2021), ("2022-26", lambda d: d.year >= 2022)):
                R = [r for r in res if pf(r[0])]; real = np.array([r[1][side][j] for r in R]); nul = np.array([[x[side][j] for x in r[2]] for r in R])
                diff = np.log(real + 1e-9) - np.log(nul + 1e-9).mean(1)            # per day: real vs its own shuffles (log ratio)
                z = diff.mean() / diff.std(ddof=1) * np.sqrt(len(diff)); zs.append(z)
                line.append(f"{pn}: real median {np.median(real):.2f} vs null {np.median(nul):.2f} (z {z:+.1f})")
            flag = "  <- CLIMAX SIGNAL" if min(abs(zs[0]), abs(zs[1])) >= 3 and np.sign(zs[0]) == np.sign(zs[1]) else ""
            say(f"   day {side} | {nm:44s} | " + " | ".join(line) + flag)
    os.makedirs(os.path.join(H, "out"), exist_ok=True)
    open(os.path.join(H, "out", f"reversal_vol_{mk}.md"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "NQ")
