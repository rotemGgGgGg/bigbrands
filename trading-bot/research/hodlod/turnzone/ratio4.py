"""At which reward does a rule win 35 %? Section 15's entry (75 % / 25 %, 09:30-11:00, with us, up to 3 a day, stop 35), fixed stop and fixed target.   python ratio4.py"""
from freqcheck import *
for nme, st in (("75/25", (2, 1, 3, 2)), ("85/15", (3, 0, 3, 2))):
    M = mask(P, st); print(nme + ": target | period: win, zero point, pts a trade, trades a month")
    for g in (1, 1.5, 2, 2.5, 3, 4, 5):
        t = run(M, be=999, tgt=g); print(f"  1:{g:<4}" + " | ".join(f"{n} {np.mean(z.v > 0):.0%} (zero {-z.v[z.v <= 0].mean() / (z.v[z.v > 0].mean() - z.v[z.v <= 0].mean()):.0%}) {z.v.mean():+.1f} t {dt(z):+.1f} {len(z) / len(q) * 21:.0f}/m" for n, z, q in cut(t)))
