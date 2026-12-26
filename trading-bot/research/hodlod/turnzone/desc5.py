"""What was at the five entries: map distance, every known level, the push before it."""
from zones import *
W = world("NQ"); X = W["X"]; day = W["day"]; u = W["u"]
E = [("2026-04-13", 19*60+48, 1, 24924.75), ("2026-11-12", 8*60+16, 1, 28014.75), ("2026-11-16", 21*60+23, -1, 28045.25), ("2026-10-26", 18*60+45, -1, 29343.), ("2026-10-26", 21*60+56, -1, 29189.75)]
for ds, mm, g, p in E:
    d = day.get_loc(pd.Timestamp(ds)); m = (mm - 1080) % 1440; sn = -g; V, H, L, C, O_ = levels(W, "NQ", sn); P = p * g; U = u[d]; l = last(np.array([m]))[0]
    lo = L[d, :m + 1]; hi = H[d, :m + 1]; b = X["l"][d] if g == 1 else -X["h"][d]
    print(f"\n{ds} {day[d].day_name()} {mm//60}:{mm%60:02d} {'long' if g==1 else 'short'} {p} | sigma {U:.0f} pts | from 18:00 open {(P-O_[d,0])/U:+.2f} sigma | this-end odds {W['pl' if g==1 else 'ph'][d,l]:.2f} | new extreme of day {b[m-1:m+2].min()<=lo[:max(m-1,1)].min()} | day end {L[d,:END].min()-P:+.1f} pts from entry | push 5/15/30/60m " + " ".join(f"{(P-C[d,max(m-k,0)])/U:+.2f}" for k in (5,15,30,60)) + f" | range in minute {H[d,m]-L[d,m]:.0f}")
    print("   next minutes low vs entry", [round(float(x-P),1) for x in L[d,m:m+6]], "| best to 16:45", round(float(H[d,m:END].max()-P)), "| worst before +100:", round(float(P-L[d,m:m+int(first((H[d:d+1,m:END]>=P+100))[0]%9999)+1].min()),1))
    k = sorted(((float((P - (v[0][d, m] if v[0].ndim == 2 else v[0][d])) ), n) for n, v in V.items() if v[1] <= m), key=lambda z: abs(z[0])); print("   nearest levels:", " | ".join(f"{n} {x:+.0f}" for x, n in k[:7] if abs(x) < .2 * U))
    for r in (100, 50, 25): print(f"   to round {r}: {((p + r/2) % r) - r/2:+.2f}", end="")
    f = np.concatenate([L[max(d-5,0):d].reshape(-1), L[d,:max(m-30,1)]]); print("   | prior swing lows within 6 pts, last 5 days:", int((np.abs(f - P) < 6).sum()), "minutes")
