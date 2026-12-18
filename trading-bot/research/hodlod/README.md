# HOD / LOD — measurement only (stage 1)

Spec: `PROMPT.md`. Code: `hodlod.py`. Output: `RESULTS.md`, written by the run on the PC (real Databento NQ + ES).

    cd trading-bot\research
    python hodlod\hodlod.py            (full run, ~20-40 min)
    python hodlod\hodlod.py --quick    (every 3rd day)

Tested in the cloud on fake data only (fake5): the causality check passed 300/300, and the engine found a planted
pattern (PDH/PDL 4/4). The fake run also exposed a bias in the shifted-twin test. Levels that sit near the price
(equal highs, the overnight range, the 09:30 open) beat their shifted twins even on a random walk. So the Q2 and Q3
verdicts count a level only when its real-minus-twins gap is larger than the same gap on the random walk.
