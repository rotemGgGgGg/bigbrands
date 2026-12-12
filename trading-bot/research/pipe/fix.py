"""LONDON FIX - known flows at known minutes (the Gotobi family, done for the user's "test it anyway").
WMR 4pm London fix (FX benchmark used to value and hedge global portfolios) and the LBMA gold fixes (10:30 and 15:00 London).
For each market x fix: the return in the 30 minutes INTO the fix and the 30 minutes OUT of it, in basis points, on
2018-2023 / 2024-2025 / the Chrysos year - all days, and the last business day of the month on its own (rebalancing).
Month-end direction test: into the 4pm fix on the last business day, does the pair move AGAINST its month-to-date move
(portfolios selling what rose)? -> the mean of -sign(month-to-date) x return into the fix, and its t.
Control: the same 30-minute windows at every other half hour 08:00-20:00 London -> the share of control windows with a
larger |t|, i.e. how special the fix minute really is.
Cost reference: ~0.5-1 bp a round trip in GBPUSD futures, ~0.5 bp in gold.
    python pipe\\fix.py      -> pipe\\out\\fix.md
"""
import os, sys, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
from data import DATA
PER = dict(find=("2018-01-01", "2023-12-31"), judge=("2024-01-01", "2025-12-11"), chrysos=("2025-12-12", "2026-12-31"))
MKTS = dict(GBPUSD="duka/GBPUSD.npz", XAUUSD="duka/XAUUSD.npz")
FIXES = dict(GBPUSD=["16:00"], XAUUSD=["10:30", "15:00", "16:00"])
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)
def tst(x): x = np.asarray(x, float); x = x[~np.isnan(x)]; return float(x.mean() / x.std(ddof=1) * np.sqrt(len(x))) if len(x) > 2 and x.std() > 0 else 0.0


def main():
    say("LONDON FIX | 30 min into / out of each fix, basis points | find 2018-23 | judge 2024-25 | Chrysos year")
    for mk, f in MKTS.items():
        p = DATA + f
        if not os.path.exists(p): say(f"\n{mk}: no file {p}"); continue
        z = np.load(p); t = pd.to_datetime(z["t"] * 60, unit="s", utc=True).tz_convert("Europe/London").tz_localize(None)
        px = pd.Series(z["c"], index=t); px = px[~px.index.duplicated()]; px = px[px.index >= pd.Timestamp("2017-12-01")]
        px = px[px.index.day_of_week < 5]; m1 = px.resample("1min").last().ffill()
        days = pd.DatetimeIndex(sorted(set(m1.index.normalize()))); days = days[days.day_of_week < 5]
        me = set(pd.Series(days).groupby([days.year, days.month]).max())   # last business day of each month in the data
        def ret(d, a, b):
            pa, pb = m1.get(d + pd.Timedelta(a)), m1.get(d + pd.Timedelta(b))
            return np.nan if pa is None or pb is None or not pa > 0 else (pb / pa - 1) * 1e4
        for fx in FIXES[mk]:
            fxt = pd.Timedelta(fx + ":00")
            rows = []
            for d in days:
                mtd0 = m1.get(d.replace(day=1) + pd.Timedelta("08:00:00")) if d in me else None
                rows.append(dict(d=d, me=d in me, into=ret(d, fxt - pd.Timedelta("30min"), fxt), out=ret(d, fxt, fxt + pd.Timedelta("30min")),
                                 mtd=(m1.get(d + fxt - pd.Timedelta("30min")) / mtd0 - 1) if mtd0 else np.nan))
            D = pd.DataFrame(rows)
            say(f"\n## {mk} fix {fx} London")
            for lab, sub in (("all days", D), ("month-end", D[D.me])):
                for col in ("into", "out"):
                    cells = []
                    for pn, (a, b) in PER.items():
                        x = sub[(sub.d >= a) & (sub.d <= b)][col]; cells.append(f"{x.mean():+6.2f} bp t {tst(x):+5.1f} n {x.notna().sum():4d}")
                    say(f"  {lab:9s} {col:4s} | " + " | ".join(cells))
            if fx == "16:00":
                cells = []
                for pn, (a, b) in PER.items():
                    s2 = D[D.me & (D.d >= a) & (D.d <= b)]; x = -np.sign(s2.mtd) * s2.into; cells.append(f"{x.mean():+6.2f} bp t {tst(x):+5.1f} n {x.notna().sum():3d}")
                say(f"  month-end AGAINST month-to-date, into the fix | " + " | ".join(cells))
            # control: the same 30-min windows at other half hours, on find
            ctr = []
            for hh in pd.timedelta_range("08:30:00", "20:00:00", freq="30min"):
                if hh == fxt: continue
                x = [ret(d, hh - pd.Timedelta("30min"), hh) for d in days[(days >= PER["find"][0]) & (days <= PER["find"][1])]]
                ctr.append(abs(tst(x)))
            real = abs(tst(D[(D.d >= PER["find"][0]) & (D.d <= PER["find"][1])].into))
            say(f"  control: {np.mean(np.array(ctr) >= real):.0%} of the other half hours have |t| >= the fix's into-move on find ({real:.1f})")
    os.makedirs(os.path.join(H, "out"), exist_ok=True)
    open(os.path.join(H, "out", "fix.md"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")


if __name__ == "__main__":
    main()
