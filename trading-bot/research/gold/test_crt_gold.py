"""Known-answer tests for crt_gold.py (run: python gold/test_crt_gold.py)."""
import numpy as np
import crt_gold as G

res = []
def check(name, got, want, tol=1e-6):
    ok = got == want if not isinstance(want, float) else (got is not None and abs(got - want) < tol)
    print(f"  {'PASS' if ok else 'FAIL'}  {name}: got {got}, want {want}"); res.append(ok)

def build(day0, path):
    """path = {NY minute of day: (o, h, l, c)} for one day; flat at 2000 elsewhere, 1-minute bars 00:00-23:59."""
    t = day0 * 1440 + np.arange(1440); o = np.full(1440, 2000.0); h = o.copy(); l = o.copy(); c = o.copy()
    for m, (a, b, d, e) in path.items(): o[m], h[m], l[m], c[m] = a, b, d, e
    return dict(t=t, o=o, h=h, l=l, c=c)

print("crt_gold tests")
D0 = 20000                                                         # some day number
# London range 03:00-04:00 = 1995-2005 (high at 03:10, low at 03:40). 04:20 sweep to 2007 and the 04:24 close 2003 back inside -> short.
P = {190: (2000, 2005, 2000, 2000), 220: (2000, 2000, 1995, 2000), 260: (2000, 2007, 2000, 2004), 264: (2004, 2004, 2003, 2003),
     300: (2003, 2003, 1996, 1996)}
M = G.build if False else build(D0, P); B = G.five(M)
rg = G.ranges(B, "london")
check("1 London range high/low", (rg[0][0], rg[0][1]), (2005.0, 1995.0))
check("1 window = 04:00 .. 07:55 5m bars", (int(B["t"][rg[0][2]] % 1440), int(B["t"][rg[0][3]] % 1440)), (240, 475))
sig = G.signals(B, rg, "inside", "none")
check("2 one short at the 04:20 bar", [(int(B["t"][j] % 1440), d) for j, d, *_ in sig], [(260, -1)])
check("2 sweep extreme 2007", sig[0][4], 2007.0)
st, tp = G.levels(-1, 2003.0, 2005.0, 1995.0, 2007.0, "wick", "1R")
check("3 wick stop 2007.10, 1R target 1998.90", (round(st, 2), round(tp, 2)), (2007.1, 1998.9))
st2, tp2 = G.levels(-1, 2003.0, 2005.0, 1995.0, 2007.0, "wick", "opp")
check("3 'opp' target = range low 1995", tp2, 1995.0)
R = G.run(M, B, sig, "wick", "1R", 240)
check("4 1R hit at 05:00 -> (4.1 - 0.35) / 4.1", R[0][1], (4.1 - 0.35) / 4.1)
# 5. 'deep' needs the sweep >= 20% of the 10-dollar range = 2 dollars beyond: 2007 - 2005 = 2 -> ok; 'mss' needs the close below the previous bar low
check("5 deep accepts a 2-dollar sweep", len(G.signals(B, rg, "deep", "none")), 1)
check("5 mss: close 2003 not below the previous bar low (2000) -> no trade", G.signals(B, rg, "mss", "none"), [])
# 6. stop first: same path but at 04:30 price spikes to 2008 before the target
P6 = dict(P); P6[270] = (2003, 2008, 2003, 2006)
M6 = build(D0, P6); B6 = G.five(M6); s6 = G.signals(B6, G.ranges(B6, "london"), "inside", "none")
check("6 stopped -> (-4.1 - 0.35) / 4.1", G.run(M6, B6, s6, "wick", "1R", 240)[0][1], (-4.1 - 0.35) / 4.1)
# 7. time exit: 60 minutes, no stop or target -> out at the 60th minute close (flat after 05:00 is 1996... use a quiet path)
P7 = {190: (2000, 2005, 2000, 2000), 220: (2000, 2000, 1995, 2000), 260: (2000, 2007, 2000, 2004), 264: (2004, 2004, 2003, 2003)}
M7 = build(D0, P7); M7["c"][265:] = 2002.0; M7["o"][265:] = 2002.0; M7["h"][265:] = 2002.0; M7["l"][265:] = 2002.0
B7 = G.five(M7); s7 = G.signals(B7, G.ranges(B7, "london"), "inside", "none")
check("7 time exit after 60 min at 2002 -> (1 - 0.35) / 4.1", G.run(M7, B7, s7, "wick", "1R", 60)[0][1], (1.0 - 0.35) / 4.1)
# 8. random control keeps the same risk and reward in dollars
Rr = G.run(M, B, sig, "wick", "1R", 240, rng=np.random.default_rng(1))
check("8 random control trades once", len(Rr), 1)
# 9. Asia range 20:00-00:00 of the day before belongs to the next day's window 00:00-05:00
Ma = build(D0, {1210: (2000, 2010, 2000, 2000), 1300: (2000, 2000, 1990, 2000)}); Mb = build(D0 + 1, {60: (2000, 2012, 2000, 2008), 64: (2008, 2008, 2006, 2006)})
Mab = {k: np.r_[Ma[k], Mb[k]] for k in Ma}; Bab = G.five(Mab); ra = G.ranges(Bab, "asia")
check("9 asia range 1990-2010 traded the next morning", [(r[0], r[1], int(Bab["t"][r[2]] % 1440)) for r in ra if r[0] == 2010.0], [(2010.0, 1990.0, 0)])
check("9 asia short at 01:00", [(int(Bab["t"][j] % 1440), d) for j, d, *_ in G.signals(Bab, ra, "inside", "none")], [(60, -1)])
# 10. prop: +1R x 8 trades at 1% -> pass
rows = [(D0 * 1440 + 7 * 1440 * 0 + 600 + k * 1440, 1.0) for k in range(8)]
check("10 prop pass with 8 winners", G.prop(rows, 1900, 2100)[0], 100.0)
print(f"\n{sum(res)} of {len(res)} checks passed")
raise SystemExit(0 if all(res) else 1)
