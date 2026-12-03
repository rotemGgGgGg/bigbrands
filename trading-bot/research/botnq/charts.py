"""SVG charts of every BOT NQ trade for the eye review (no plotting packages: plain SVG).
For each trade in trades_fixed.csv: a 1-minute chart (75 min before to 15 min after his entry) and a 5-minute chart
(6 h before to 30 min after), Israel time, with:
  his entry (triangle + dashed line + label), the prior-30-minute high/low at his entry (dotted),
  fractal swing points (2 bars each side) as dots, 1-minute FVGs of the window (shaded, until filled or entry),
  on the 5-minute chart: open 1H / 4H gaps near price (shaded bands) and PDH / PDL / Asia / London highs and lows.
    python botnq/charts.py   -> botnq/charts.json  (one record per trade: id, title, svg1, svg5, facts)
"""
import os, json, numpy as np, pandas as pd

H = os.path.dirname(os.path.abspath(__file__))
UP, DN, INK, MUTE, ACC = "#26A69A", "#EF5350", "#E6E6EA", "#8A8A94", "#FFD54F"


def load():
    out = []
    for f in ("nov_full_1m.csv", "recent_1m.csv"):
        D = pd.read_csv(os.path.join(H, f)); h = D.ny.str[:2].astype(int)
        t = pd.to_datetime(D.date) + pd.to_timedelta(h, unit="h") + pd.to_timedelta(D.ny.str[3:].astype(int), unit="m")
        if "full" in f: t = t.where(h < 18, t - pd.Timedelta(days=1))
        out.append(D.assign(t=t).set_index("t")[["o", "h", "l", "c"]])
    X = pd.concat(out).sort_index(); return X[~X.index.duplicated()]


def agg(X, rule, off="0min"):
    return X.resample(rule, offset=off, label="left", closed="left").agg({"o": "first", "h": "max", "l": "min", "c": "last"}).dropna()


def il(t): return (t + pd.Timedelta(hours=7)).strftime("%H:%M")


def svg(B, entry_t, side, epx, extra, W=980, Hh=360, gaps=(), bands=(), levels=(), swings=True):
    L, R, T, Bm = 64, 120, 16, 30
    lo = min(B.l.min(), epx) ; hi = max(B.h.max(), epx)
    pad = (hi - lo) * 0.06; lo -= pad; hi += pad
    n = len(B); cw = (W - L - R) / max(n, 1)
    x = lambda i: L + (i + 0.5) * cw
    y = lambda p: T + (hi - p) / (hi - lo) * (Hh - T - Bm)
    ti = {t: i for i, t in enumerate(B.index)}
    s = [f'<svg viewBox="0 0 {W} {Hh}" xmlns="http://www.w3.org/2000/svg" role="img" font-family="ui-monospace,monospace" font-size="11">',
         f'<rect width="{W}" height="{Hh}" fill="#121216"/>']
    for k in range(6):
        p = lo + (hi - lo) * k / 5
        s.append(f'<line x1="{L}" x2="{W - R}" y1="{y(p):.1f}" y2="{y(p):.1f}" stroke="#23232b"/><text x="{W - R + 6}" y="{y(p) + 4:.1f}" fill="{MUTE}">{p:,.0f}</text>')
    for a, b, c, lab in bands:
        if b < lo or a > hi: continue
        s.append(f'<rect x="{L}" width="{W - L - R}" y="{y(min(b, hi)):.1f}" height="{y(max(a, lo)) - y(min(b, hi)):.1f}" fill="{c}" opacity="0.13"/>'
                 f'<text x="{L + 4}" y="{y(min(b, hi)) + 12:.1f}" fill="{c}">{lab}</text>')
    for p, lab in levels:
        if lo < p < hi:
            s.append(f'<line x1="{L}" x2="{W - R}" y1="{y(p):.1f}" y2="{y(p):.1f}" stroke="#7E57C2" stroke-dasharray="6 4"/><text x="{W - R + 6}" y="{y(p) - 3:.1f}" fill="#B39DDB">{lab}</text>')
    for i0, i1, a, b, d in gaps:
        s.append(f'<rect x="{x(i0) - cw / 2:.1f}" width="{max(cw, x(i1) - x(i0)):.1f}" y="{y(b):.1f}" height="{max(1, y(a) - y(b)):.1f}" fill="{UP if d == 1 else DN}" opacity="0.22"/>')
    for i, (t, r) in enumerate(B.iterrows()):
        c = UP if r.c >= r.o else DN
        s.append(f'<line x1="{x(i):.1f}" x2="{x(i):.1f}" y1="{y(r.h):.1f}" y2="{y(r.l):.1f}" stroke="{c}"/>'
                 f'<rect x="{x(i) - cw * 0.35:.1f}" width="{max(1, cw * 0.7):.1f}" y="{y(max(r.o, r.c)):.1f}" height="{max(1, abs(y(r.o) - y(r.c))):.1f}" fill="{c}"/>')
    if swings:
        h, l = B.h.values, B.l.values
        for j in range(2, n - 2):
            if h[j] > max(h[j - 2:j]) and h[j] >= max(h[j + 1:j + 3]): s.append(f'<circle cx="{x(j):.1f}" cy="{y(h[j]) - 6:.1f}" r="2.6" fill="{INK}"/>')
            if l[j] < min(l[j - 2:j]) and l[j] <= min(l[j + 1:j + 3]): s.append(f'<circle cx="{x(j):.1f}" cy="{y(l[j]) + 6:.1f}" r="2.6" fill="{INK}"/>')
    for p, lab in extra:
        s.append(f'<line x1="{L}" x2="{W - R}" y1="{y(p):.1f}" y2="{y(p):.1f}" stroke="{MUTE}" stroke-dasharray="2 3"/><text x="{W - R + 6}" y="{y(p) + 12:.1f}" fill="{MUTE}">{lab}</text>')
    ei = min(range(n), key=lambda i: abs((B.index[i] - entry_t).total_seconds()))
    s.append(f'<line x1="{L}" x2="{W - R}" y1="{y(epx):.1f}" y2="{y(epx):.1f}" stroke="{ACC}" stroke-dasharray="5 3"/>')
    tri = (f'{x(ei):.1f},{y(epx) + 4:.1f} {x(ei) - 7:.1f},{y(epx) + 16:.1f} {x(ei) + 7:.1f},{y(epx) + 16:.1f}' if side == 1 else
           f'{x(ei):.1f},{y(epx) - 4:.1f} {x(ei) - 7:.1f},{y(epx) - 16:.1f} {x(ei) + 7:.1f},{y(epx) - 16:.1f}')
    s.append(f'<polygon points="{tri}" fill="{ACC}"/><text x="{W - R + 6}" y="{y(epx) + 4:.1f}" fill="{ACC}" font-weight="700">{"LONG" if side == 1 else "SHORT"} {epx:,.0f}</text>')
    step = max(1, n // 9)
    for i in range(0, n, step):
        s.append(f'<text x="{x(i):.1f}" y="{Hh - 10}" fill="{MUTE}" text-anchor="middle">{il(B.index[i])}</text>')
    s.append("</svg>"); return "".join(s)


def open_gaps(X, rule, off, before, near, span=600):
    b = agg(X[X.index < before], rule, off); b = b[b.index + pd.Timedelta(rule) <= before]; out = []
    for k in range(2, len(b)):
        for d in (1, -1):
            a, z = (b.h.iloc[k - 2], b.l.iloc[k]) if d == 1 else (b.h.iloc[k], b.l.iloc[k - 2])
            if z <= a or min(abs(near - a), abs(near - z)) > span: continue
            after = X[(X.index >= b.index[k] + pd.Timedelta(rule)) & (X.index < before)]
            if (d == 1 and (after.l <= a).any()) or (d == -1 and (after.h >= z).any()): continue
            out.append((a, z, d, b.index[k]))
    return out


if __name__ == "__main__":
    X = load(); T = pd.read_csv(os.path.join(H, "trades_fixed.csv")).sort_values(["date", "t0"]); recs = []
    days = sorted(set(X.index.normalize()))
    for n_, t in enumerate(T.itertuples()):
        ent = pd.Timestamp(t.date) + pd.Timedelta(hours=int(t.t0[:2]) - 7, minutes=int(t.t0[3:])); side = 1 if t.side == "long" else -1
        w = X[(X.index >= ent - pd.Timedelta("30min")) & (X.index < ent)]
        extra = [(w.h.max(), "30m high"), (w.l.min(), "30m low")]
        B1 = X[(X.index >= ent - pd.Timedelta("75min")) & (X.index <= ent + pd.Timedelta("15min"))]
        h, l = B1.h.values, B1.l.values; ii = list(B1.index); gaps = []
        ei = next((i for i, tt in enumerate(ii) if tt >= ent), len(ii) - 1)
        for k in range(2, ei + 1):
            for d in (1, -1):
                a, z = (h[k - 2], l[k]) if d == 1 else (h[k], l[k - 2])
                if z - a < 1: continue
                end = next((m for m in range(k + 1, ei + 1) if (d == 1 and l[m] <= a) or (d == -1 and h[m] >= z)), ei)
                gaps.append((k - 2, end, a, z, d))
        dd = pd.Timestamp(t.date); i = days.index(dd) if dd in days else None
        lv = []
        if i:
            pdd = days[i - 1]
            while pdd.weekday() >= 5: pdd = days[days.index(pdd) - 1]
            g = lambda a, b: X[(X.index >= a) & (X.index < b)]
            rth = g(pdd + pd.Timedelta("9h30min"), pdd + pd.Timedelta("16h")); asia = g(dd - pd.Timedelta("6h"), dd); lon = g(dd + pd.Timedelta("2h"), dd + pd.Timedelta("5h"))
            for v, lab in ((rth.h.max(), "PDH"), (rth.l.min(), "PDL"), (asia.h.max(), "Asia H"), (asia.l.min(), "Asia L"), (lon.h.max(), "London H"), (lon.l.min(), "London L")):
                if not np.isnan(v): lv.append((v, lab))
        bands = []
        for rule, off, col, lab in (("4h", "2h", "#42A5F5", "4H gap"), ("1h", "0h", "#FFB74D", "1H gap")):
            for a, z, d, tt in open_gaps(X, rule, off, ent, t.epx, 400)[:3]:
                bands.append((a, z, col, f"{lab} {'up' if d == 1 else 'down'} ({il(tt)} {tt:%d.%m})"))
        B5 = agg(X[(X.index >= ent - pd.Timedelta("6h")) & (X.index <= ent + pd.Timedelta("30min"))], "5min")
        recs.append(dict(id=f"t{n_ + 1}", n=n_ + 1, date=t.date, t0=t.t0, side=t.side, epx=float(t.epx), arrows=str(t.arrows),
                         svg1=svg(B1, ent, side, t.epx, extra, gaps=gaps),
                         svg5=svg(B5, ent, side, t.epx, [], gaps=(), bands=bands, levels=lv)))
    json.dump(recs, open(os.path.join(H, "charts.json"), "w")); print(len(recs), "charts")
