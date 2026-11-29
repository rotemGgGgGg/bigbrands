"""Known-answer tests for psp.py (run: python dfr/test_psp.py)."""
import numpy as np, pandas as pd
import psp as PS

res = []
def check(name, got, want):
    ok = got == want if not isinstance(want, float) else (got is not None and abs(got - want) < 1e-6)
    print(f"  {'PASS' if ok else 'FAIL'}  {name}: got {got}, want {want}"); res.append(ok)

def sess(cdl, base=10050.0, C=10000.0, M=10000.0, Sx=1000.0):
    """cdl = {5-min bar: (o, h, l, c)}; minute 0 of the bar opens at o, minute 1 makes the high, 2 the low, 3-4 close."""
    o = np.full(1380, base); h = o.copy(); l = o.copy(); c = o.copy(); last = base
    for m in range(1380):
        b, k = divmod(m, 5)
        if b in cdl:
            O, H, L, Cc = cdl[b]
            row = {0: (O, O, O, O), 1: (O, H, min(O, Cc), H), 2: (H, max(O, Cc), L, L), 3: (L, Cc, Cc, Cc), 4: (Cc, Cc, Cc, Cc)}[k]
            if k == 3: row = (L, max(L, Cc), min(L, Cc), Cc)
            o[m], h[m], l[m], c[m] = row
        else:
            o[m] = h[m] = l[m] = c[m] = last
        last = c[m]
    return dict(d=pd.Timestamp("2026-10-20"), o=o, h=h, l=l, c=c, C=C, M=M, Sx=Sx, G=0.0)

print("psp tests")
# blue zone = 10000 +/- 15 = 9985-10015 (ladders far away with Sx 1000)
NQ = {190: (10030, 10032, 10010, 10022), 191: (10022, 10030, 10018, 10028), 200: (10028, 10100, 10028, 10095)}
ES = {190: (4990, 5001, 4989, 4999), 191: (4999, 5000, 4985, 4986)}           # 190: NQ red ES green, 191: NQ green ES red = PSP both
s, e = sess(NQ), sess(ES, base=5000.0, C=0.0, M=0.0)
O, H, L, C = PS.five(s)
check("1 5-min candle 190 = (o, h, l, c)", (O[190], H[190], L[190], C[190]), (10030.0, 10032.0, 10010.0, 10022.0))
check("1 PSP at 190 (NQ red, ES green) and 191 (NQ green, ES red)", (bool(PS.psp_mask(PS.five(s), PS.five(e))[190]), bool(PS.psp_mask(PS.five(s), PS.five(e))[191])), (True, True))
Z = PS.zones_of(s)
g = PS.signals(s, e, "2psp", "rth", Z)
check("2 one long signal at bar 190 in the blue zone", [(j, d) for j, d, z in g], [(190, 1)])
check("2 zone = blue 9985-10015", g[0][2], (9985.0, 10015.0))
# entry at the close of 191 (10028), stop swing = low 10010 - 0.5 -> risk 18.5; 2R = 10065 hit in bar 200
r = PS.trade(s, 190, 1, g[0][2], Z, "2psp", "close", "swing", "2R")
check("3 risk 18.5", r[2], 18.5); check("3 2R hit -> (37 - 1) / 18.5", r[0], 36 / 18.5)
r = PS.trade(s, 190, 1, g[0][2], Z, "2psp", "close", "zone", "2R")
check("3 zone stop 9984.5 -> risk 43.5", r[2], 43.5)
# fib: limit = 10028 - 0.618 * (10028 - 10010) = 10016.876; price never comes back -> no trade
check("4 fib limit not reached -> None", PS.trade(s, 190, 1, g[0][2], Z, "2psp", "fib", "swing", "2R"), None)
# 5. second candle NOT a PSP (ES green too) -> no 2psp signal, but a 1psp signal; control 'no PSP' still finds it
ES2 = dict(ES); ES2[191] = (4999, 5009, 4998, 5008)
e2 = sess(ES2, base=5000.0, C=0.0, M=0.0)
check("5 2psp needs both", PS.signals(s, e2, "2psp", "rth", Z), [])
check("5 1psp fires", [(j, d) for j, d, z in PS.signals(s, e2, "1psp", "rth", Z)], [(190, 1)])
check("5 control without PSP fires", [(j, d) for j, d, z in PS.signals(s, e2, "2psp", "rth", Z, any_candle=True)], [(190, 1)])
# 6. coming from below -> short; '2psp+dir' needs the 2nd NQ candle red for a short
NQs = {190: (9970, 9990, 9968, 9975), 191: (9975, 9988, 9972, 9986)}
ESs = {190: (5000, 5001, 4990, 4995), 191: (4995, 4996, 4990, 4991)}           # opposite colours both candles
s2, e3 = sess(NQs, base=9970.0), sess(ESs, base=5000.0, C=0.0, M=0.0)
check("6 from below -> short", [(j, d) for j, d, z in PS.signals(s2, e3, "2psp", "rth", PS.zones_of(s2))], [(190, -1)])
check("6 2psp+dir: 2nd NQ candle green -> no short", PS.signals(s2, e3, "2psp+dir", "rth", PS.zones_of(s2)), [])
# 7. window: the same touch at bar 100 (02:20) is outside 'rth' but inside 'all'
NQ7 = {100: NQ[190], 101: NQ[191]}; ES7 = {100: ES[190], 101: ES[191]}
s7, e7 = sess(NQ7), sess(ES7, base=5000.0, C=0.0, M=0.0)
check("7 02:20 touch: rth none, all one", (len(PS.signals(s7, e7, "2psp", "rth", PS.zones_of(s7))), len(PS.signals(s7, e7, "2psp", "all", PS.zones_of(s7)))), (0, 1))
# 8. shifted zones (+300) -> the touch is gone
check("8 zones moved 300 pt -> no signal", PS.signals(s, e, "2psp", "rth", PS.zones_of(s, 300.0)), [])
print(f"\n{sum(res)} of {len(res)} checks passed")
raise SystemExit(0 if all(res) else 1)
