"""Contract-roll sessions of the NOT back-adjusted Databento continuous future (NQ.v.0 / ES.v.0).
Databento switches contract at 00:00 UTC, inside the evening of the session, so prices jump by the calendar spread
(~0.3-1 %) between the 18:00 open and the rest of that session. A trader on the front contract never sees that jump.
gaps(sym, S) -> {session date: gap in points}: $EDGE_DATA/databento/<SYM>_rolls.json (multi/databento_rolls.py) when
present, plus a > 0.3 % jump across the UTC-midnight minute on day 5-22 of Mar / Jun / Sep / Dec (pipe/ml_lab method).
Found by book2/algo_audit.py (19 Dec 2026): ASIA-VXN booked +904 bp of its +7,891 bp on 21 roll sessions; R31 traded
19 roll sessions on a fake overnight range."""
import os, json, pandas as pd
DATA = os.path.join(os.path.expanduser(os.environ.get("EDGE_DATA", "~/edge-data")), "")
_G = {}


def gaps(sym, S):
    if sym in _G: return _G[sym]
    out = {}
    if sym in ("NQ", "ES"):
        f = DATA + f"databento/{sym}_rolls.json"
        if os.path.exists(f): out.update({pd.Timestamp(k): float(g) for k, g in json.load(open(f)).items()})
        for s in S:
            d = s["d"]
            if d.month not in (3, 6, 9, 12) or not (5 <= d.day <= 22) or d in out: continue
            st = (d - pd.Timedelta(hours=6)).tz_localize("America/New_York").tz_convert("UTC")
            m0 = int(((st.normalize() + pd.Timedelta(days=1)) - st) / pd.Timedelta(minutes=1))
            if not (10 <= m0 < 1370): continue
            j = float(s["c"][m0 + 4]) - float(s["c"][m0 - 5])
            if abs(j) > 0.003 * float(s["c"][m0 - 5]): out[d] = j
    _G[sym] = out
    return out
