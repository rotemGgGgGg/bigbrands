"""AFTER the judge period was opened, so only a lead: is "map odds of the target >= 93 %" more than luck? Best of all 13 filters against 13 filters on shuffled results; neighbours; other range ends; halves.   python botcheck.py -> botcheck.txt"""
from bot import *
for sym in ("NQ", "ES"):
    r = np.random.default_rng(1); print("===", sym); day, T, p, f = bot(sym, "raw"); room, odds, past, ok = marks(sym, day, T, f); b = ok & (day >= C1); x, od, d = p[b], odds[b], day[b]; F = np.array(list(filters(room[b], od, {k: v[b] for k, v in past.items()}).values()))[1:]; F = F[F.sum(1) > 100]
    g = lambda X: ((F @ X) / F.sum(1) - X.mean()) / (X.std() * np.sqrt(1 / F.sum(1) - 1 / len(X))); real = g(x).max(); print(f"best filter of {len(F)} on real results z {real:.2f}; on shuffled results as good in {np.mean([g(r.permutation(x)).max() >= real for _ in range(4000)]):.0%}")
    for k in (.9, .91, .92, .93, .94, .95, .96): q = od >= k; print(f"  odds >= {k:.0%}: {desc(x[q], USD[sym])} || skipped: {desc(x[~q], USD[sym])}")
    for n, h in (("Jul 2023 - Mar 2025", d < "2025-04-01"), ("Apr 2025 - Dec 2026", d >= "2025-04-01")): q = od >= .93; print(f"  {n}: kept {desc(x[q & h], USD[sym])} || skipped {desc(x[~q & h], USD[sym])}")
    A = []
    for e in range(590, 621, 3): day, T, p, f = bot(sym, "raw", e); room, odds, past, ok = marks(sym, day, T, f); b = ok & (day >= C1); q = odds >= .93; A.append((e, p[b & q].mean(), p[b & ~q].mean(), (p[b & q] <= 0).mean(), (p[b & ~q] <= 0).mean()))
    A = np.array(A); print("  range ends 09:50-10:20, kept / skipped avg:", ", ".join(f"{int(a[0]) // 60}:{int(a[0]) % 60:02d} {a[1]:+.1f}/{a[2]:+.1f}" for a in A), f"| mean {A[:, 1].mean():+.2f}/{A[:, 2].mean():+.2f}, losers {A[:, 3].mean():.1%}/{A[:, 4].mean():.1%}")
