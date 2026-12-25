"""Reads the seller's NQ charts from the pixels: (1) zones of the day before / after that show at the edges -> more sigma values; (2) every coloured candle -> its time and colour strength.   python pixels.py -> pixels.txt, candles.csv"""
import os, numpy as np, pandas as pd, hodlod as H; from PIL import Image
D = os.path.join(H.H, "screens")
S = {"15": ("2026-10-01", 14, 1012), "18": ("2026-09-24", 156, 971), "19": ("2026-09-29", None, 1026), "20": ("2026-09-30", 35, 1035), "21": ("2026-09-18", 13, 1023), "22": ("2026-09-14", 15, 1024)}
SG = {d: (o, s) for m, d, o, s in H.TARGETS if m == "NQ"}
def bands(mask, gap=3, least=6):
    y = np.flatnonzero(mask); 
    if not len(y): return []
    c = np.split(y, np.flatnonzero(np.diff(y) > gap) + 1); return [(int(a[0]), int(a[-1])) for a in c if len(a) >= least]
def tint(a, col):                                                                          # pale zone fill
    r, g, b = a[..., 0], a[..., 1], a[..., 2]; return ((g - r > 6) & (g - b > 5) & (g - r < 45) & (g > 175)) if col == "g" else ((r - g > 10) & (r - b > 8) & (r - g < 60) & (r > 190))
if __name__ == "__main__":
    df = H.load("NQ"); key = (df.index + pd.Timedelta(hours=6)).normalize(); op = df.groupby(key).o.first(); out = []; W = {"g": (.560, .645), "r": (.745, .855)}
    for n, (d, x0, x1) in S.items():
        a = np.asarray(Image.open(f"{D}/{n}.png").convert("RGB")).astype(int); a = a[:2330]; o, s = SG[d]; mid = a[:, x1 - 60:x1 - 12]; P = []
        for c in "gr":
            for lo, hi in bands(tint(mid, c).mean(1) > .6, 4, 14): P.append((c, lo, hi))
        print(n, d, "main-day bands", P)
        g = [p for p in P if p[0] == "g" and p[1] > 300]; r = [p for p in P if p[0] == "r" and p[1] > 300]; A = [min(g, key=lambda p: p[1])] if g else []; B = [max(r, key=lambda p: p[2])] if r else []
        if not A or not B: print("   cannot calibrate"); continue
        ys = [A[0][1], A[0][2], B[0][2], B[0][1]]; ps = [o - .56 * s, o - .645 * s, o + .745 * s, o + .855 * s]; k, q = np.polyfit(ys, ps, 1); print(f"   {k:.4f} points a pixel, fit error {np.abs(np.polyval([k, q], ys) - ps).max():.1f} points")
        days = list(op.index); i = days.index(pd.Timestamp(d))
        for nm, xa, xb, j in (("after", x1 + 5, x1 + 26, i + 1), ("before", 0, (x0 or 0) - 4, i - 1)):
            if xb - xa < 5 or j >= len(days): continue
            Z = a[:, xa:xb]; e = {}
            for c in "gr":
                for lo, hi in bands(tint(Z, c).mean(1) > .25, 60, 14):
                    if lo > 250: e.setdefault(c, []).append((lo, hi))
            print(f"   {nm} {days[j].date()} open {op.iloc[j]:.0f}:", {c: [(round(k * lo + q, 1), round(k * hi + q, 1)) for lo, hi in v] for c, v in e.items()})
        t0 = pd.Timestamp(d) - pd.Timedelta(hours=6); x0_ = x0 if x0 is not None else x1 - (x1 - 14) ; sat = a.max(2) - a.min(2); R_, G_, B_ = a[..., 0], a[..., 1], a[..., 2]; w = (x1 - x0_) / 92
        for q_ in range(92):
            xc = x0_ + (q_ + .5) * w; C = a[330:2300, int(xc - w * .3):int(xc + w * .3) + 1].reshape(-1, 3); r_, g_, b_ = C.T; m = (b_ > 120) & (b_ - np.minimum(r_, g_) > 60); dark = (C.max(1) < 75)
            if m.sum() > 25: v = np.median(C[m], 0); out.append((n, d, t0 + pd.Timedelta(minutes=15 * q_), int(m.sum()), int(dark.sum()), *v.astype(int)))
    X = pd.DataFrame(out, columns="img day time px dark r g b".split()); X.to_csv("candles.csv", index=False); print(X.to_string())
