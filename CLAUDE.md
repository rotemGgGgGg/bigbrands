# Project notes for Claude

## Edge Lab · Learn section must stay in sync
`trading-bot/edge-lab/public/js/learn/content.js` holds the Hebrew quant lessons shown in the local Edge Lab app
(`#learn`) and on the published Edge Lab page (served there as `learn.js`).
Whenever research changes something a lesson explains — a strategy's verdict or numbers, a gate, the Monte Carlo
method, the placebo tests, a new factory result — update the matching lesson (or add one) in the same change.
Lessons read live numbers from the registry, so after `python3 build.py` in `trading-bot/research/lab` most examples
update by themselves; check the prose around them still matches.

After a registry change: run `python3 build.py`, then republish the Edge Lab page with `data.json` and `learn.js`.

## Edge Lab · design
Before any UI work in `trading-bot/edge-lab`, read `PRODUCT.md` and `DESIGN.md` there: what the app is for, what the
user has rejected, and the glass system new pages are built with (`public/css/glass.css`). Pages are being moved to it
one at a time and each one is agreed with the user first. Flow (`public/flow/`) keeps its look; new order-flow features are added on request (footprint added 13 Dec 2026).

## Answer format when the user writes /rotem (or /רותם)
Hebrew, no prose: one line "what was checked", then a table (version | win rate | avg per trade + $ per MNQ |
risk : reward | good / not good), then one line "bottom line". Nothing else.
