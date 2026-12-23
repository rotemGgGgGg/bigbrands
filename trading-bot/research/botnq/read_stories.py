"""READ STORIES - locate every arrow of the story charts on the real NQ bars, by pixels instead of by eye.
Each chart is registered on our 1-minute data (price labels give the y scale; bar spacing and x offset are fitted so that the
drawn ink matches the bars' highs and lows). Then every arrow is mapped to its bar.
    python botnq/read_stories.py   -> botnq/stories_arrows.csv (+ overlays in the folder given as argument)"""
import os, sys, numpy as np, pandas as pd
from PIL import Image
from scipy import ndimage as nd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import mimic_factory as MF
X = MF.load(); f = pd.read_csv(os.path.join(H, "recent_all_1m.csv")); hh = f.ny.str[:2].astype(int)
t = pd.to_datetime(f.date) + pd.to_timedelta(hh, unit="h") + pd.to_timedelta(f.ny.str[3:].astype(int), unit="m"); t = t.where(hh < 18, t - pd.Timedelta(days=1))
Y = pd.DataFrame({k: f[k].values.astype(float) for k in "ohlcv"}, index=t); X = pd.concat([X, Y[Y.index > X.index[-1]]]).sort_index()
# story: (day or None = search, bar minutes, (price, y), (price, y), (Israel hour, x), (hour, x), chart box x0 y0 x1 y1)
ST = {120: (None, 1, (28700, 216), (28000, 679), (14, 101), (18, 356), (99, 205, 427, 690)),
 121: ("2026-11-16", 2, (27600, 662), (27400, 798), (12, 80), (18, 211), (48, 425, 270, 880)),
 122: ("2026-11-17", 5, (27500, 288), (27000, 626), (12, 141), (18, 298), (60, 200, 430, 900)),
 123: ("2026-11-18", 3, (27700, 172), (26900, 502), None, None, (97, 200, 265, 503)),
 124: ("2026-11-19", 2, (27500, 492), (27000, 664), (12, 162), (18, 296), (117, 275, 345, 772)),
 125: ("2026-11-20", 2, (26500, 245), (26000, 443), (14, 110), (18, 281), (80, 135, 310, 645)),
 126: ("2026-11-23", 1, (26500, 169), (26000, 367), (15 + 35 / 60, 82), (16, 261), (93, 75, 300, 590)),
 127: ("2026-11-24", 2, (26900, 89), (26000, 493), (12, 86), (18, 216), (60, 160, 282, 640)),
 128: ("2026-11-25", 2, (26000, 177), (25000, 497), (12, 73), (18, 202), (60, 140, 270, 590)),
 129: ("2026-11-30", 2, (27300, 125), (26800, 522), (15, 132), (18, 219), (64, 145, 270, 580)),
 130: ("2026-12-01", 2, (27600, 178), (27000, 568), (12, 93), (18, 263), (99, 140, 312, 600)),
 132: ("2026-12-02", 2, (27400, 317), (27200, 471), (15, 119), (18, 209), (43, 130, 250, 590)),
 267: ("2026-12-16", 2, (26680, 138), (26040, 574), (15, 93), (18, 163), (39, 120, 240, 580))}
NAME = {267: "story_267_loss_wed_1612.png"}
OV = sys.argv[1] if len(sys.argv) > 1 else None; rows = []
def runs(ink):                                                    # longest vertical ink run group per column: top, bottom
    top = np.where(ink.any(0), ink.argmax(0), -1); bot = np.where(ink.any(0), ink.shape[0] - 1 - ink[::-1].argmax(0), -1); return top, bot
for s, (day, w, p1, p2, t1, t2, box) in ST.items():
    im = np.asarray(Image.open(os.path.join(H, "stories", NAME.get(s, f"story_{s}.png"))).convert("RGB")).astype(int); x0, y0, x1, y1 = box
    A = im[y0:y1, x0:x1]; R, G, B = A[..., 0], A[..., 1], A[..., 2]
    red = (R - G > 55) & (R - B > 45); blue = (B - R > 55) & (B - G > 25); ink = (A.max(2) < 110) & (A.max(2) - A.min(2) < 40)
    lab, n = nd.label(ink, np.ones((3, 3))); sz = nd.sum(ink, lab, range(1, n + 1)); big = np.argsort(-sz)[:12]                 # the price series: big blobs
    ink = np.isin(lab, [b + 1 for b in big if sz[b] >= 25])
    ink &= ~((ink.sum(1) > .8 * ink.shape[1])[:, None]); top, bot = runs(ink); use = np.flatnonzero(top >= 0)
    k = (p2[1] - p1[1]) / (p2[0] - p1[0]); yof = lambda p, dy: p1[1] + (p - p1[0]) * k + dy - y0
    cand = [day] if day else [str(d.date()) for d in pd.bdate_range("2026-11-02", "2026-11-15")]; best = (9e9,)
    for d in cand:
        D = X[(X.index >= pd.Timestamp(d) - pd.Timedelta("5h")) & (X.index < pd.Timestamp(d) + pd.Timedelta("17h"))]
        if len(D) < 500: continue
        b = D.resample(f"{w}min").agg({"o": "first", "h": "max", "l": "min", "c": "last"}).dropna(); il = (b.index - pd.Timestamp(d)).total_seconds().values / 3600 + 7
        i0 = lambda h_: int(np.searchsorted(il, h_ - 1e-6)); bh, bl = b.h.values, b.l.values
        if t1: sp0 = (t2[1] - t1[1]) / (i0(t2[0]) - i0(t1[0])); grid = [(sp, t1[1] + dx - i0(t1[0]) * sp) for sp in sp0 * np.linspace(.96, 1.04, 33) for dx in np.arange(-9, 9.1, .5)]
        else: grid = [(sp, xr - i0(19.5) * sp) for sp in np.linspace(.6, 1.6, 81) for xr in np.arange(215, 240, .5)]
        cx = np.arange(len(b))
        for sp, off in grid:
            col = np.round(off + cx * sp).astype(int) - x0; ok = (col >= 0) & (col < x1 - x0)
            if ok.sum() < 20: continue
            ch = np.full(x1 - x0, -1e9); cl = np.full(x1 - x0, 1e9); 
            for q in range(-int(sp / 2), int(sp / 2) + 1):                  # wide bars cover several columns
                cq = np.clip(col[ok] + q, 0, x1 - x0 - 1); np.maximum.at(ch, cq, bh[ok]); np.minimum.at(cl, cq, bl[ok])
            m = use[ch[use] > 0]
            if len(m) < .5 * len(use): continue
            for dy in (-6, -4, -2, 0, 2, 4, 6):
                e = np.minimum(np.abs(top[m] - yof(ch[m], dy)), 15) + np.minimum(np.abs(bot[m] - yof(cl[m], dy)), 15); e = e.mean() / 2 + 8 * (1 - len(m) / len(use))
                if e < best[0]: best = (e, d, sp, off, dy, b, il)
    e, d, sp, off, dy, b, il = best; print(f"\nstory {s}: {d} | {w}m bars, {sp:.3f} px a bar, mean ink error {e:.1f} px (= {e/abs(k):.0f} pts), dy {dy}")
    for nm, mk in (("sell", red), ("buy", blue)):
        lab, n = nd.label(nd.binary_dilation(mk, np.ones((3, 3))))
        for j in range(1, n + 1):
            yy, xx = np.nonzero((lab == j) & mk)
            if not (9 <= len(xx) <= 400 and np.ptp(xx) <= 16 and np.ptp(yy) <= 26): continue
            xc = (xx.min() + xx.max()) / 2 + x0; pos = (xc - off) / sp; i = int(round(pos)); ya, yb = yy.min(), yy.max()
            if not 0 <= i < len(b): continue
            pt = lambda y: p1[0] + (y + y0 - dy - p1[1]) / k; r = b.iloc[i]; hhmm = lambda v: f"{int(v + 1e-6):02d}:{int(round((v % 1) * 60)) % 60:02d}"
            # same bar neighbourhood: his arrows float a few px outside the bar -> which bar fits best on this arrow's side
            near = [q for q in range(i - 2, i + 3) if 0 <= q < len(b) and abs(q - pos) <= max(1.6 / sp, .6)]
            gap = lambda q: (yof(b.h.iloc[q], dy) - yb) if nm == "sell" else (ya - yof(b.l.iloc[q], dy))
            fits = " ".join(f"{hhmm(il[q])}:{gap(q):.0f}" for q in near)
            print(f"   {nm:4s} x {xc:5.1f} -> bar {hhmm(il[i])} (+-{.7/sp:.1f} bars) h {r.h:.0f} l {r.l:.0f} | arrow spans {pt(yb):.0f}..{pt(ya):.0f}, {yb-ya+1} px tall | gap px by bar {fits}")
            rows.append(dict(story=s, date=d, tf=w, side=nm, bar=hhmm(il[i]), x=xc, px_bar=round(sp, 3), hi=r.h, lo=r.l, arrow_lo=round(pt(yb), 1), arrow_hi=round(pt(ya), 1), tall=yb - ya + 1, err_px=round(e, 1)))
    if OV:
        O = np.repeat(np.repeat(A.astype(np.uint8), 3, 0), 3, 1)
        for i in range(len(b)):
            x = int((off + i * sp - x0) * 3 + 1)
            if 0 <= x < O.shape[1]:
                a, z = int(yof(b.h.iloc[i], dy) * 3), int(yof(b.l.iloc[i], dy) * 3); O[max(a, 0):max(z, 0) + 1, x] = (0, 170, 0)
        Image.fromarray(O).save(os.path.join(OV, f"ov_{s}.png"))
pd.DataFrame(rows).to_csv(os.path.join(H, "stories_arrows.csv"), index=False)
