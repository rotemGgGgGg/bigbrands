"""Known-answer tests for psp_factory.py (run: python dfr/test_psp_factory.py)."""
import numpy as np, pandas as pd
import psp_factory as F, psp as PS

res = []
def check(name, got, want):
    ok = got == want if not isinstance(want, float) else (got is not None and abs(got - want) < 1e-6)
    print(f"  {'PASS' if ok else 'FAIL'}  {name}: got {got}, want {want}"); res.append(ok)

def sess(cdl, base=10050.0, C=10000.0, M=10000.0, Sx=1000.0, date="2024-10-21"):
    o = np.full(1380, base); h = o.copy(); l = o.copy(); c = o.copy(); last = base
    for m in range(1380):
        b, k = divmod(m, 5)
        if b in cdl:
            O, H, L, Cc = cdl[b]
            row = {0: (O, O, O, O), 1: (O, H, min(O, Cc), H), 2: (H, max(O, Cc), L, L), 3: (L, max(L, Cc), min(L, Cc), Cc), 4: (Cc, Cc, Cc, Cc)}[k]
            o[m], h[m], l[m], c[m] = row
        else:
            o[m] = h[m] = l[m] = c[m] = last
        last = c[m]
    return dict(d=pd.Timestamp(date), o=o, h=h, l=l, c=c, C=C, M=M, Sx=Sx)

print("psp_factory tests")
# 1. swing: bar 190 makes a new 1-hour low -> long setup; asia: Asia range is flat 10050 -> any break counts
s = sess({190: (10050, 10050, 10030, 10045), 191: (10045, 10060, 10044, 10058), 200: (10058, 10120, 10058, 10110)})
D = F.setups(s, None, "swing")
check("1 swing: bar 190 new 1h low -> long", int(D[190]), 1)
check("1 asia: bar 191 breaks both sides (outside candle) -> no direction", int(F.setups(s, None, "asia")[191]), 0)
check("1 asia: bar 200 only above the Asia high -> short", int(F.setups(s, None, "asia")[200]), -1)
prev = sess({100: (10040, 10070, 10040, 10060)}, base=10040.0, date="2024-10-18")   # yesterday: high 10070, low 10040
check("1 pdhl: bar 190 trades below yesterday's low 10040 -> long", int(F.setups(s, prev, "pdhl")[190]), 1)
# 2. trades: 2 PSP candles (ES opposite colours at 190 and 191), long, entry close 191 = 10058, stop 10030 - 0.5 -> risk 28.5
es = sess({190: (5000, 5010, 4999, 5008), 191: (5008, 5009, 4990, 4992)}, base=5000.0, C=0.0, M=0.0)
P = PS.psp_mask(PS.five(s), PS.five(es))
check("2 PSP at 190 and 191", (bool(P[190]), bool(P[191])), (True, True))
e20 = np.full(276, 10000.0)
r = F.trades(s, e20, D, P, "2", "none", "rth", "2R")
check("2 one trade, 2R = 10115 hit (high 10120) -> (57 - 1) / 28.5", [round(x, 9) for x in r], [round(56 / 28.5, 9)])
# 3. mss: needs a close above the signal candles' high 10060 within 30 min. Bar 200 is 45 min later -> no trade;
#    with a breakout close 10070 at bar 193 -> entry 10070, held flat to 15:45 -> (0 - 1) / (10070 - 10029.5)
check("3 mss breakout too late -> no trade", F.trades(s, e20, D, P, "2", "mss", "rth", "15:45"), [])
s3 = sess({190: (10050, 10050, 10030, 10045), 191: (10045, 10060, 10044, 10058), 193: (10058, 10072, 10057, 10070)})
r = F.trades(s3, e20, F.setups(s3, None, "swing"), PS.psp_mask(PS.five(s3), PS.five(es)), "2", "mss", "rth", "15:45")
check("3 mss entry 10070 at bar 193, flat to 15:45", [round(x, 6) for x in r], [round(-1 / (10070 - 10029.5), 6)])
# 4. ema: EMA above the entry close blocks a long
check("4 ema filter blocks", F.trades(s, np.full(276, 10100.0), D, P, "2", "ema", "rth", "2R"), [])
# 5. psp 'none' ignores the ES colours; psp '1' needs only 190
check("5 'none' trades without PSP", len(F.trades(s, e20, D, np.zeros(276, bool), "none", "none", "rth", "2R")), 1)
check("5 window 'am' 09:30-12:00 includes 190", len(F.trades(s, e20, D, P, "1", "none", "am", "2R")), 1)
print(f"\n{sum(res)} of {len(res)} checks passed")
raise SystemExit(0 if all(res) else 1)
