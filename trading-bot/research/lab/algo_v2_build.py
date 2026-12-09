"""THE ALGO v2 page data - the round 72 book (OLD + NB + ASIA-VXN + R31 + R40 + R54 + R58) vs OLD (RDM + Gotobi).
Writes research/lab/algo_v2.json for the Edge Lab "The Algo" section. Same legs, costs and weights as prop/algo5.py (71b).
    cd C:\\Users\\User\\bigbrands\\trading-bot\\research
    git pull
    python lab\\algo_v2_build.py
    git add lab\\algo_v2.json ..\\edge-lab\\public\\data\\algo_v2.json
    git commit -m "algo v2 data"
    git push
"""
import os, sys, json, datetime as dt, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "prop"))
import algo5 as A5
from algo4 import dd
A3 = A5.A3
BOOK = A5.OLD + ["NB-NQ", "ASIA-VXN", "R31", "R40", "R54", "R58"]
LEVELS = (("careful", "זהיר", 0.05), ("normal", "רגיל", 0.10), ("bold", "נועז", 0.15), ("aggressive", "אגרסיבי", 0.20))
INFO = {
    "RDM-NQ": ("RDM", "בוקר שמתנגד לאתמול - נכנסים עם הבוקר ב-9:44, יוצאים ב-15:45", "NQ"),
    "GOTOBI": ("Gotobi", "זרימת הדולר-ין של יפן בימי תשלום (5, 10, 15...)", "JPY"),
    "NB-NQ": ("רצועת הרעש", "המחיר יוצא מהרעש הרגיל של השעה - הולכים איתו, בדיקה כל חצי שעה", "NQ"),
    "ASIA-VXN": ("ASIA-VXN", "לילה של פחד (VXN גבוה) - לונג 18:00 עד 03:00", "NQ"),
    "R31": ("לילה רחב", "לילה רחב מהרגיל - הולכים נגדו בבוקר, 9:30 עד 12:00", "NQ"),
    "R40": ("מרג'ין קול", "אחרי יום קריסה ופתיחה חלשה - קונים ב-10:00", "NQ"),
    "R54": ("אחרי פקיעה", "השבוע שאחרי פקיעת האופציות החודשית - לונג כל השבוע", "NQ"),
    "R58": ("סוף חודש", "הלילה שבין החודש לחודש הבא - לונג", "NQ"),
}


def rr(x):
    w, l = x[x > 0], x[x < 0]; return float(w.mean() / -l.mean()) if len(w) and len(l) else None


def r2(v, k=2): return None if v is None or not np.isfinite(v) else round(float(v), k)


if __name__ == "__main__":
    import dfr_zones
    S = dfr_zones.load(); D = A5.NI.prep(S); F = A3.frame(A5.legs(S, D, 1.0))
    new = A5.combine(F, BOOK); old = A5.combine(F, A5.OLD)
    new, old = new[new.index.year >= 2012], old[old.index.year >= 2012]
    idx = new.index.intersection(old.index); new, old = new.reindex(idx).fillna(0.0), old.reindex(idx).fillna(0.0)
    yrs = len(set(idx.year)); yr = lambda r: r.groupby(r.index.year).apply(lambda z: (1 + z).prod() - 1)
    yn, yo = yr(new), yr(old)
    levels = []; wkx = None
    for key, he, v in LEVELS:
        r = new * (v / 0.10); ro = old * (v / 0.10); y = yr(r); y0 = yr(ro)
        w = pd.DataFrame({"n": (1 + r).cumprod(), "o": (1 + ro).cumprod()}).resample("W-FRI").last().dropna(); wkx = w.index
        levels.append(dict(key=key, name=he, vol=v, ann=r2(A5.ann(r), 4), worst_year=r2(y.min(), 4), best_year=r2(y.max(), 4),
                           dd=r2(dd(r), 4), worst_day=r2(r.min(), 4), old_ann=r2(A5.ann(ro), 4), old_dd=r2(dd(ro), 4),
                           years=[r2(y[k], 4) for k in y.index], old_years=[r2(y0[k], 4) for k in y0.index],
                           eq=[r2(x, 4) for x in w["n"]], old_eq=[r2(x, 4) for x in w["o"]], ddc=[r2(x, 4) for x in (w["n"] / w["n"].cummax() - 1)]))
    act = new[new != 0]; mo = new.groupby([new.index.year, new.index.month]).apply(lambda z: (1 + z).prod() - 1)
    legs = []
    for k in BOOK:
        x = F[k][(F.index.year >= 2012) & (F[k] != 0)]; nm, desc, mk = INFO[k]
        legs.append(dict(id=k, name=nm, desc=desc, market=mk, trades_yr=r2(len(x) / yrs, 0), win=r2(100 * np.mean(x > 0), 1),
                         rr=r2(rr(x)), sharpe=r2(A3.shp(F[k], 2012, 2026)), new=k not in A5.OLD))
    out = dict(
        built=dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"), first=str(idx[0].date()), last=str(idx[-1].date()), n_years=yrs,
        paper_start="2026-12-01",
        book=dict(sharpe=r2(A3.shp(new, 2012, 2026)), sharpe_oos=r2(A3.shp(new, 2023, 2026)), win_days=r2(100 * np.mean(act > 0), 1),
                  rr=r2(rr(act)), win_months=r2(100 * np.mean(mo > 0), 1), years_pos=int((yn > 0).sum()),
                  trades_yr=r2(sum(((F[k] != 0) & (F.index.year >= 2012)).sum() for k in BOOK) / yrs, 0),
                  ann=r2(A5.ann(new), 4), dd=r2(dd(new), 4), best_day=r2(new.max(), 4), worst_day=r2(new.min(), 4)),
        old=dict(sharpe=r2(A3.shp(old, 2012, 2026)), sharpe_oos=r2(A3.shp(old, 2023, 2026)), ann=r2(A5.ann(old), 4), dd=r2(dd(old), 4),
                 years_pos=int((yo > 0).sum())),
        levels=levels, legs=legs,
        years=[dict(y=int(y), new=r2(yn[y], 4), old=r2(yo[y], 4)) for y in yn.index],
        months={str(y): [r2(mo.get((y, m), np.nan), 4) for m in range(1, 13)] for y in sorted(set(idx.year))},
        year_list=[int(y) for y in yn.index], dates=[d.strftime("%Y-%m-%d") for d in wkx],
    )
    for f in (os.path.join(H, "algo_v2.json"), os.path.join(H, "..", "..", "edge-lab", "public", "data", "algo_v2.json")):   # the page + the local app
        json.dump(out, open(f, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print(f"algo_v2.json: {yrs} years, NEW Sharpe {out['book']['sharpe']} / OLD {out['old']['sharpe']}, {len(wkx)} weekly points")
    print("next:  git add lab\\algo_v2.json ..\\edge-lab\\public\\data\\algo_v2.json  &&  git commit -m \"algo v2 data\"  &&  git push")
