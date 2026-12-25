"""Day map - shared core. Sessions 18:00-17:00 NY as matrices of 5-minute bars, a volatility forecast made only from earlier days, honest line distances.
TRAIN 2011-2019 fits everything, TEST 2020-2026 only judges."""
import os, re, sys; import numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(H, "../.."); sys.path.insert(0, os.path.join(H, "..")); import hodlod as HL
TMP = os.environ.get("BT_TMP", H); SPLIT = pd.Timestamp("2020-01-01"); N = 276; COST = {"NQ": 1.0, "ES": .5, "GOLD": .3}; USD = {"NQ": 2, "ES": 5, "GOLD": 10}
FOMC = """20110126 20110315 20110427 20110622 20110809 20110921 20111102 20111213 20120125 20120313 20120425 20120620 20120801 20120913 20121024 20121212 20130130 20130320 20130501 20130619 20130731 20130918 20131030 20131218
20140129 20140319 20140430 20140618 20140730 20140917 20141029 20141217 20150128 20150318 20150429 20150617 20150729 20150917 20151028 20151216 20160127 20160316 20160427 20160615 20160727 20160921 20161102 20161214
20170201 20170315 20170503 20170614 20170726 20170920 20171101 20171213 20180131 20180321 20180502 20180613 20180801 20180926 20181108 20181219 20190130 20190320 20190501 20190619 20190731 20190918 20191030 20191211"""
def events(ix):
    f = set(pd.to_datetime(FOMC.split())) | set(pd.to_datetime(re.search(r'F = """(.*?)"""', open(R + "/quant_loop/iter03_fomc.py", encoding="utf-8").read(), re.S).group(1).split())) | {pd.Timestamp("2026-10-28"), pd.Timestamp("2026-12-09")}
    nfp = (ix.weekday == 4) & (ix.day <= 7) & ~((ix.month == 1) & (ix.day <= 3)) | (ix.weekday == 4) & (ix.month == 1) & (ix.day > 7) & (ix.day <= 10)
    return pd.DataFrame({"NFP": nfp, "FOMC": ix.isin(list(f))}, index=ix)
def load1(m):
    if m == "GOLD":
        z = np.load(HL.DATA + "/duka/XAUUSD.npz"); t = z["t"]
    else: z = np.load(f"{HL.DATA}/databento/{m}.npz"); t = z["t"]
    k = t >= 21562560                                                                     # 2010-12-31
    ix = pd.to_datetime(t[k] * 60, unit="s", utc=True).tz_convert("America/New_York").tz_localize(None) if m != "GOLD" else pd.to_datetime(t[k] * 60 - 18000, unit="s")     # the gold file is New York clock + 5 h all year (jobs report lands on 08:30 only this way)
    d = pd.DataFrame({c: z[c][k].astype(float) for c in "ohlcv"}, index=ix)
    if m != "GOLD": e = HL.load(m); e = e[e.index > d.index.max()].copy(); e["v"] = np.nan; d = pd.concat([d, e])
    d = d[(d.h >= d.l) & np.isfinite(d.c)]; return d[~d.index.duplicated()].sort_index()
def mats(m):
    f = f"{TMP}/daymap_{m}.npz"
    if os.path.exists(f): z = np.load(f); return pd.DatetimeIndex(z["day"]), {k: z[k] for k in "ohlcv"}
    d = load1(m); mn = (d.index.hour * 60 + d.index.minute - 1080) % 1440; k = mn < 1380; d, mn = d[k], mn[k]; s = (d.index + pd.Timedelta(hours=6)).normalize(); g = d.groupby([s, mn // 5]).agg(dict(o="first", h="max", l="min", c="last", v="sum")); X = {q: g[q].unstack().reindex(columns=range(N)) for q in "ohlcv"}
    n = X["c"].notna().sum(axis=1); ok = (n >= 230) & (X["c"].index.weekday < 5) & X["c"].iloc[:, :6].notna().any(axis=1); X = {q: x[ok] for q, x in X.items()}; c = X["c"].ffill(axis=1); c = c.where(c.notna(), X["o"].bfill(axis=1)); o = X["o"].where(X["o"].notna(), c); hh = X["h"].where(X["h"].notna(), c); ll = X["l"].where(X["l"].notna(), c)
    A = dict(o=o.values, h=hh.values, l=ll.values, c=c.values, v=X["v"].fillna(0).values); np.savez(f, day=o.index.values, **A); return o.index, A
def frame(m):
    day, A = mats(m); S = pd.DataFrame(index=day); S["o"] = A["o"][:, 0]; S["h"] = A["h"].max(1); S["l"] = A["l"].min(1); S["c"] = A["c"][:, -1]; r = np.diff(np.log(np.c_[S.o, A["c"]]), axis=1); S["rv"] = (r ** 2).sum(1); S["up"] = S.h / S.o - 1; S["dn"] = 1 - S.l / S.o; S = pd.concat([S, events(day)], axis=1); return S, A, r
def forecast(S, how):
    """sigma for each day from earlier days; how = 'ewma' (one number) or 'smart' (regression of log volatility fitted on TRAIN)"""
    lv = np.log(np.sqrt(S.rv)); e = lambda a: np.log(np.sqrt(S.rv.ewm(alpha=a, min_periods=20).mean())).shift()
    if how == "seller": return np.exp(e(.03)) / 1.208, None
    X = pd.DataFrame({"one": 1., "slow": e(.03), "mid": e(.1), "fast": e(.4)}, index=S.index)
    if how == "smart":
        r = np.log(S.c / S.o).shift(); sd = np.exp(X.mid); X["fell"] = (-(r / sd)).clip(0, 4); X["rng"] = np.log((S.h - S.l) / S.o).shift() - X.mid
        for d, n in ((0, "Mon"), (1, "Tue"), (3, "Thu"), (4, "Fri")): X[n] = (S.index.weekday == d) * 1.
        X["NFP"] = S.NFP * 1.; X["FOMC"] = S.FOMC * 1.
    ok = X.notna().all(axis=1) & np.isfinite(lv); tr = ok & (S.index < SPLIT); b = np.linalg.lstsq(X[tr].values, lv[tr].values, rcond=None)[0]; return np.exp(pd.Series(X.values @ b, index=S.index)), dict(zip(X.columns, b.round(4)))
