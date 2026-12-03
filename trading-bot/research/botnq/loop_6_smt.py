"""Loop #6: SMT with ES at his break events vs the other break events (select_events_N30.csv).
  smt_top   - before a SHORT: within the last 60 min the highest NQ bar made a new 60-min high while ES at that minute
              (+-1) did NOT make its own new 60-min high (NQ swept, ES failed) - mirror for longs. The lesson's SMT.
  smt_any   - the same with either market failing (ES swept, NQ failed counts too)
  es_led    - at the break minute ES had already broken its own 30-min level the same way in the last 3 minutes
  es_lag    - ES has NOT broken its 30-min level the same way within +-2 min of the NQ break (NQ alone)"""
import numpy as np, pandas as pd
def load(files):
    out = []
    for f in files:
        D = pd.read_csv(f); h = D.ny.str[:2].astype(int)
        t = pd.to_datetime(D.date) + pd.to_timedelta(h, unit="h") + pd.to_timedelta(D.ny.str[3:].astype(int), unit="m")
        if "full" in f: t = t.where(h < 18, t - pd.Timedelta(days=1))
        out.append(D.assign(t=t).set_index("t")[["o", "h", "l", "c"]])
    X = pd.concat(out).sort_index(); return X[~X.index.duplicated()]
N = load(["nov_full_1m.csv", "recent_1m.csv"]); E_ = load(["nov_full_1m_ES.csv", "recent_1m_ES.csv"])
E_ = E_.reindex(N.index).ffill()
def nh(X, n): return X.h > X.h.rolling(n).max().shift(1)
def nl(X, n): return X.l < X.l.rolling(n).min().shift(1)
NH, NL, EH, EL = nh(N, 60), nl(N, 60), nh(E_, 60), nl(E_, 60)
NH30, NL30, EH30, EL30 = nh(N, 30), nl(N, 30), nh(E_, 30), nl(E_, 30)
if __name__ == "__main__":
    EV = pd.read_csv("select_events_N30.csv", parse_dates=["t"])
    def feats(t, s):
        w = N[(N.index >= t - pd.Timedelta("60min")) & (N.index < t)]
        if not len(w): return {}
        m = w.h.idxmax() if s == -1 else w.l.idxmin()
        nq_sw = (NH if s == -1 else NL).get(m, False); es_sw = (EH if s == -1 else EL)[(EH.index >= m - pd.Timedelta("1min")) & (EH.index <= m + pd.Timedelta("1min"))].any()
        es_sw2 = (EH if s == -1 else EL)[(EH.index >= t - pd.Timedelta("60min")) & (EH.index < t)]
        smt_top = bool(nq_sw and not es_sw)
        em = E_[(E_.index >= t - pd.Timedelta("60min")) & (E_.index < t)]; me = em.h.idxmax() if s == -1 else em.l.idxmin()
        smt_es = bool((EH if s == -1 else EL).get(me, False) and not (NH if s == -1 else NL)[(NH.index >= me - pd.Timedelta("1min")) & (NH.index <= me + pd.Timedelta("1min"))].any())
        eb = EH30 if s == 1 else EL30
        es_led = bool(eb[(eb.index >= t - pd.Timedelta("3min")) & (eb.index < t)].any())
        es_lag = not bool(eb[(eb.index >= t - pd.Timedelta("2min")) & (eb.index <= t + pd.Timedelta("2min"))].any())
        return dict(smt_top=smt_top, smt_any=smt_top or smt_es, es_led=es_led, es_lag=es_lag)
    F = pd.DataFrame([feats(r.t, r.side) for r in EV.itertuples()]); EV = pd.concat([EV, F], axis=1)
    k = int(EV.taken.sum())
    for f in ("smt_top", "smt_any", "es_led", "es_lag"):
        print(f"{f:8} his breaks {EV[EV.taken][f].mean():5.0%} ({int(EV[EV.taken][f].sum())}/{k}) | other breaks {EV[~EV.taken][f].mean():5.0%}")
    A = EV[EV.day_with & EV.wk_with]
    for f in ("smt_top", "smt_any", "es_led", "es_lag"):
        m = A[f].astype(bool); tp = int((m & A.taken).sum()); n = int(m.sum())
        print(f"  day&week + {f:8}: keeps {n:3d} breaks, {tp}/{k} his, precision {tp / max(n, 1):.0%}")
    m = ~A.es_lag.astype(bool); tp = int((m & A.taken).sum()); n = int(m.sum())
    print(f"  day&week + ES confirms (not es_lag): keeps {n} breaks, {tp}/{k} his, precision {tp / max(n, 1):.0%}  | day&week alone: {len(A)} breaks, {int(A.taken.sum())}/{k}")
