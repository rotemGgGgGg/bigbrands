# Edge Lab: product notes

register: product

## Who uses it
Rotem and Yarik, two futures traders who build and run their own strategies on the Nasdaq-100 future (NQ) and the yen.
One of them opens it at a trading desk at night, on a large monitor next to NinjaTrader, to see where the book stands,
to check what the markets are doing, and to jump into Flow (the live order-flow chart). They also show it to other
traders: the first page has to make the results look as good as they honestly are.

## What it is for
- Home: the book's results at a glance, and the two markets it trades. The front door and the page they show people.
- Flow: the live order-flow terminal (its own full-screen app in `public/flow/`). Keep its look; on 13 Dec 2026 the user asked
  for order-flow features inspired by senzoukria.com (ideas only, no copying): footprint first (key F); then (13 Dec, user: "redesign it") the Pulse theme (navy, cyan ask, rose bid) as the new default, a session CVD pane (key C), a sold / bought price ladder with book depth when the bridge sends it (key L), and an uppercase caption line naming what the pane shows. On 22 Dec 2026 the user made Flow their trading platform (TradingView dropped): bubbles sized by contracts only, readable footprint, VWAP bands, trading panel v2 (risk + stop in points -> size, Auto mini/micro), NQ / MNQ / ES / MES picker (one FlowBridge port each), ray / arrow / horizontal ray / Fib tools, a draggable favorites bar, indicators with Edge Script (a small Pine-like language), and three modes: Flow, Mira (light) and Flow+ (pro order flow). CVD removed. Self-tests: test/flow_selftest.js and test/flow_phase3_test.js.
- Flow desktop (26 Dec 2026, user: "make it an exe"): `trading-bot/flow-desktop` wraps the same Flow 1:1 in an Electron window (Flow.exe), reads the files from the repo so `git pull` updates it, background throttling off and GPU forced on. `Start Trading.bat` opens Flow.exe when installed. Speed (26 Dec): low-latency opaque canvas, a live message is drawn the moment it arrives (max one draw per 4 ms, for 240 Hz screens), and the bottom bar shows ⚡ Flow's own delay (arrival -> screen, p95) and feed +ms (how much later than usual the data arrives). Test: arrival -> screen median 14 -> 4 ms, p95 22 -> 6 ms. Layered drawing: the whole chart is kept on an offscreen canvas and redrawn only when the view, a setting, a click, the slow version (4x a second) or the candle changes (or once a second); on every other trade only a strip around the live candle is drawn again, every layer in the original order, so the picture matches the pre-layer version (1cd1533) except anti-aliasing on the strip's edge column. The strip is as narrow as the biggest bubble near the live candle allows, lives on its own canvas and is reused while only the mouse moves; strip edges are on whole device pixels. vs 1cd1533: 0 px in 3 set-ups. ⚡ Performance button (bottom bar): no blur, glow, shadows, animations, watermark or bubble halos; trading tools unchanged. Trading panel v3 (28 Dec 2026, user): every card in the P&L card's style; today's P&L alone, max loss in its own card, account picker / Arm / Flatten / Risk / Stop with drawn icons (no emoji), Buy / Sell with no sub-text, a Size card (25 / 50 / 75 / 100 % of the risk size, shows the contracts), the ladder moved into the panel under Buy / Sell (chart ladder only when the panel is off). Removed from the panel: the size line, Buy @ click, Sell @ click, Auto BE, Clear.
- The Algo: the book's whole record on the viewer's account (every year, every month, the strategies inside, the tests).
  The account and risk level are chosen here and used by Home.
- The rest: the research behind the book (strategies, tests, Monte Carlo, lessons, the research agent).

## How it should feel
A trading terminal behind clear glass, out in space. Bloomberg's seriousness and density of fact, Apple's restraint and
materials. Black sky with slowly drifting stars, glass slabs with lit rims, white type, one accent colour.
Few things on a page, each of them real and each of them doing something when touched.

## What they have rejected (do not repeat)
- Anything that "looks AI": glow gradients, glowing cards, gradient text, "LIVE" pills, pulsing orbs.
- Jargon status lines in small uppercase mono with dots between them ("BOOK v2 · 8 LEGS · PAPER SINCE ..."). Say it in
  plain words or leave it out.
- A made-up logo. The real lockup is `public/img/edge-lab-mark.png`.
- A stylised or tinted world map. The map is a satellite photo with real daylight.
- A page that looks like a different product: its own background over the sky, a centred hero title, a 3D surface,
  section tags in uppercase mono (the old Algo page).
- Wide tables. Four columns at most, only the ones that matter.
- Long explanations and hint lines under charts.

## What they have asked for
- Every chart can be zoomed, dragged and opened to fill the window.
- The colour themes in Settings must really apply everywhere (gold is gold): the logo's red, the lit rims of the
  glass and the Flow button all take the chosen colour.
- Logos and flags where they name something real (the Chicago flag and the Nasdaq mark, the Japanese flag and the yen).
- Numbers that look good: large figures, small visuals (year bars), not a long label / value list.
- Under the big number on Home only "Since ... on a $... account" (the backtest sentence was removed at their request;
  the word "Backtest" stays once, small, in the header of "The book").
- Numbers must be true: everything on screen comes from the research files.

## References they gave
- A glass sidebar over a colourful liquid background: almost clear glass, a bright lit rim, nested glass chips.
- alloresearch.app/algo for the Algo page (clean, monochrome, generous). Later (9 Dec 2026) they asked for The Algo to
  have "the same vibe as the whole terminal": the report page with its own background and 3D surface was rejected.
- A Mixkit video of a night sky for the background.
