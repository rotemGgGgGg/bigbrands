"""Every Edge Lab strategy with a mechanical entry, re-exited the prop way (small target, stop 2-5 x target) and judged
by hunt2.evaluate: win rate vs the coin line, vs random side, and $ per $81 on the Lucid Pro 25K business sim.
Entries kept exactly as each strategy defines them; only the exit changes. Strategy entries on other price feeds (AVP on
the Nasdaq CFD, SP model) are moved to NQ by their New York minute and side; entry price = NQ at that minute.
  rdm      09:45 NY: 09:00->09:45 move against yesterday's RTH candle -> today's direction (FOMC days skipped)
  avp      AVP LVN rejection (allo/avp_port.py, 5-min, real volume)      avpeq  AVP signals the ridge equation keeps
  sp_A/B   SP model trades (edge-data sp_trades_A/B.csv)                 + the 12 Prop Hunt setups
Strategies without a usable entry list (gotobi = FX; pluto = per-day R only; the dead factories) are skipped.
    python prop\\rework.py    (~15-30 min)  -> prop\\rework_results.txt
"""
import os, sys, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); R0 = os.path.join(H, "..")
for p in ("dfr", "creative", "macro", "allo", "spmodel"): sys.path.insert(0, os.path.join(R0, p))
sys.path.insert(0, H)
from hunt import setups, J, bias_1h
from hunt2 import more_setups, evaluate
DATA = os.path.join(os.path.expanduser(os.environ.get("EDGE_DATA", "~/edge-data")), "")


def locate(S):
    idx = {s["d"].normalize(): i for i, s in enumerate(S)}
    def at(t):                                                  # NY naive timestamp -> (session index, minute)
        d = (t + pd.Timedelta(hours=6)).normalize(); i = idx.get(d)
        if i is None: return None
        k = int((t - (d - pd.Timedelta(hours=6))).total_seconds() // 60)
        return (i, k) if 0 <= k < 1379 else None
    return at


def from_times(S, at, rows):
    ev = []
    for t, sd in rows:
        x = at(pd.Timestamp(t))
        if x and sd in (1, -1): i, k = x; ev.append((i, k, int(sd), float(S[i]["c"][k]), False))
    return ev


def rdm(S):
    try:
        import fomc; fo = {pd.Timestamp(d).normalize() for d in fomc.dates()}
    except Exception: fo = set()
    ev = []
    for i in range(1, len(S)):
        s, p = S[i], S[i - 1]
        if s["d"].normalize() in fo: continue
        yd = np.sign(p["c"][J(16, 0) - 1] - p["o"][J(9, 30)]); td = np.sign(s["o"][J(9, 45)] - s["o"][J(9, 0)])
        if yd and td and yd != td: k = J(9, 45); ev.append((i, k, int(td), float(s["o"][k]), True))
    return ev


if __name__ == "__main__":
    from dfr_zones import load
    S = load(); at = locate(S); B = bias_1h(S); E = {"rdm": rdm(S)}; notes = []
    try:
        import avp_port as P
        T = P.run("USATECHIDXUSD", 5); E["avp"] = from_times(S, at, [(t, int(np.sign(r.entry - r.stop))) for t, r in T.iterrows()])
    except Exception as e: notes.append(f"avp skipped: {e}")
    try:
        import avp_eq as AE
        D = pd.read_pickle(DATA + "avp_eq_data.pkl"); Y = D.index.year; I = D[Y <= 2019]; F = AE.FEAT
        mu, sd = I[F].values.mean(0), I[F].values.std(0); sd[sd == 0] = 1; Z = (I[F].values - mu) / sd; A = np.c_[np.ones(len(Z)), Z]
        beta = np.linalg.solve(A.T @ A + 50 * np.diag([0] + [1] * len(F)), A.T @ I.R_cost.values); pr = np.c_[np.ones(len(D)), (D[F].values - mu) / sd] @ beta
        K = D[pr > 0]; E["avpeq"] = from_times(S, at, [(t, int(np.sign(r.side))) for t, r in K.iterrows()])
    except Exception as e: notes.append(f"avpeq skipped: {e}")
    for k in "AB":
        try:
            sp = pd.read_csv(DATA + f"sp_trades_{k}.csv"); t = pd.to_datetime(sp.entry_time, utc=True).dt.tz_convert("America/New_York").dt.tz_localize(None)
            sc = next((c for c in sp.columns if c.lower() in ("side", "dir", "direction")), None)
            if sc is not None: sd = sp[sc].map(lambda v: 1 if str(v).lower() in ("1", "1.0", "long", "buy", "bull") else -1)
            else:
                ec = next(c for c in sp.columns if "entry" in c.lower() and "time" not in c.lower()); xc = next(c for c in sp.columns if "stop" in c.lower() or c.lower() == "sl")
                sd = np.sign(sp[ec] - sp[xc]).astype(int)
            E[f"sp_{k}"] = from_times(S, at, list(zip(t, sd)))
        except Exception as e: notes.append(f"sp_{k} skipped: {e}")
    E.update(setups(S, B)); E.update(more_setups(S))
    print({k: len(v) for k, v in E.items()}, notes)
    evaluate(S, E, "rework", "All Edge Lab entries, prop exits")
    if notes: open(os.path.join(H, "rework_results.txt"), "a").write("\n" + "\n".join(notes) + "\n")
