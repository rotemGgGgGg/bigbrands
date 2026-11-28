"""allo's chart indicators, rebuilt from public descriptions (see INDICATORS.md) for NQ RTH days.

Every level is returned as a zone (lo, hi, a, b): price band and the RTH minute window [a, b) where it is active.
Zone half-height = 0.1% of the day's open (about 30 NQ points at 30,000).
"""
import os, numpy as np, pandas as pd

DATA = os.path.join(os.path.expanduser(os.environ.get("EDGE_DATA", "~/edge-data")), "")
HALF = 0.001


def vxn():
    f = DATA + "vxn.csv"
    if not os.path.exists(f): return {}
    v = pd.read_csv(f); v.index = pd.to_datetime(v.DATE, format="%m/%d/%Y")
    return v.CLOSE


def eq4h():
    """Midpoint of each 4-hour block (blocks start 02:00, 06:00, 10:00, 14:00, 18:00, 22:00 NY)."""
    z = np.load(DATA + "databento/NQ.npz")
    t = pd.to_datetime(z["t"] * 60, unit="s", utc=True).tz_convert("America/New_York").tz_localize(None)
    df = pd.DataFrame({"h": z["h"], "l": z["l"]}, index=t)
    b = df.resample("4h", offset="2h").agg({"h": "max", "l": "min"}).dropna()
    return ((b.h + b.l) / 2)


class Ctx:
    """Precomputed day-level inputs shared by all indicators."""
    def __init__(self, D):
        self.D = D; self.v = vxn(); self.eq = eq4h()
        self.week = {}
        for i, (d, o, h, l, c, v) in enumerate(D):
            self.week.setdefault(d.isocalendar()[:2], []).append(i)
        keys = sorted(self.week); self.bias = {}
        for j, k in enumerate(keys):
            b = 0
            if j:
                idx = self.week[keys[j - 1]]; b = 1 if D[idx[-1]][4][-1] > D[idx[0]][1][0] else -1
            for i in self.week[k]: self.bias[i] = b
        self.vx_d = self.v.index.values if len(self.v) else np.array([], "datetime64[ns]")
        self.vx_c = self.v.values if len(self.v) else np.array([])
        self.vx_med = pd.Series(self.vx_c).rolling(252, min_periods=50).median().values if len(self.v) else np.array([])

    def _vk(self, d):
        return np.searchsorted(self.vx_d, np.datetime64(d), side="left") - 1      # last VXN close before day d

    def prev_vxn(self, d):
        k = self._vk(d) if len(self.vx_c) else -1
        return float(self.vx_c[k]) if k >= 0 else np.nan

    def weekly_bias(self, i):
        """+1 if last week closed above its open, -1 if below (RTH data)."""
        return self.bias.get(i, 0)


def z(center, op, a=0, b=390):
    return (center - HALF * op, center + HALF * op, a, b)


def levels(ctx, i, kind):
    d, o, h, l, c, v = ctx.D[i]; op = o[0]; pc = ctx.D[i - 1][4][-1]
    if kind == "blue": return [z(pc, op)]
    if kind == "ivwalls":                                   # IV Walls+ : open x VXN x sqrt(1/365) x {0.5,1,1.5,2}
        iv = ctx.prev_vxn(d)
        if not np.isfinite(iv): return []
        em = op * iv / 100 * np.sqrt(1 / 365)
        return [z(op + s * m * em, op) for m in (0.5, 1, 1.5, 2) for s in (1, -1)]
    if kind == "omega":                                     # Omega IV Walls: 75th pct of past 20 days' max excursion from open
        if i < 21: return []
        ups = [ctx.D[j][2].max() / ctx.D[j][1][0] - 1 for j in range(i - 20, i)]
        dns = [1 - ctx.D[j][3].min() / ctx.D[j][1][0] for j in range(i - 20, i)]
        return [z(op * (1 + np.percentile(ups, 75)), op), z(op * (1 - np.percentile(dns, 75)), op)]
    if kind == "am10":                                      # 10AM Dist: price at 10:00 +/- 50/75/90th pct of past post-10:00 excursions
        if i < 21: return []
        p = c[29]; ex = []
        for j in range(i - 20, i):
            cj = ctx.D[j][4]; ex.append(max(ctx.D[j][2][30:].max() - cj[29], cj[29] - ctx.D[j][3][30:].min()) / cj[29])
        return [z(p * (1 + s * np.percentile(ex, q)), op, 30, 390) for q in (50, 75, 90) for s in (1, -1)] + [z(p, op, 30, 390)]
    if kind == "eq4h":                                      # 4H EQ: midpoint of the last finished 4h block
        out = []
        for start, a, b in (("02:00", 0, 30), ("06:00", 30, 270), ("10:00", 270, 390)):
            k = pd.Timestamp(f"{d.date()} {start}")
            if k in ctx.eq.index: out.append(z(float(ctx.eq[k]), op, a, b))
        return out
    raise ValueError(kind)


# ---- filters for Noise Band entries: f(ctx, i, minute, direction) -> bool -------------------------------------------
def f_weekly(ctx, i, t, d): return ctx.weekly_bias(i) in (d, 0)
def f_vxn_high(ctx, i, t, d):
    if not len(ctx.vx_c): return True
    k = ctx._vk(ctx.D[i][0])
    return k >= 0 and np.isfinite(ctx.vx_med[k]) and ctx.vx_c[k] >= ctx.vx_med[k]
def f_volume(ctx, i, t, d):
    v0 = ctx.D[i][5][:30].sum(); past = [ctx.D[j][5][:30].sum() for j in range(max(0, i - 20), i)]
    return len(past) > 5 and v0 >= np.median(past)
def f_am10(ctx, i, t, d):
    if t <= 30: return True
    return (ctx.D[i][4][t - 1] - ctx.D[i][4][29]) * d > 0
def f_eq4h(ctx, i, t, d):
    lv = levels(ctx, i, "eq4h"); px = ctx.D[i][4][t - 1]
    act = [(lo + hi) / 2 for lo, hi, a, b in lv if a <= t < b]
    return not act or (px - act[0]) * d > 0
FILTERS = {"weekly bias": f_weekly, "VXN above 1y median": f_vxn_high, "opening volume high": f_volume,
           "side of 10:00 price": f_am10, "side of 4H EQ": f_eq4h}
