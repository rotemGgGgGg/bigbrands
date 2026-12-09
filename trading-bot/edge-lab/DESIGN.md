# Edge Lab: design system (v3, "glass over a night sky")

The app is being moved to this system one page at a time. Done: the shell (sky, sidebar), Home and The Algo.
Still on the old styles in `public/css/app.css`: Strategies (with AVP Pierce under it), Monte Carlo,
Prop Hunt, Grind, Overview, Learn, Research History, Graveyard, Settings, the research agent.
A page in this system puts `gx` on its root (the type, the figures, the focus ring) and is listed in `GLASS` in
`js/app.js` (no floating dock there: the agent opens from the sidebar or with Cmd K).
Removed on 9 Dec 2026 at the user's request: Journal, Theory Board, Portfolio Lab (their old styles are still in
`app.css` and go when that file is retired). Flow is separate and stays as it is.
New styles live in `public/css/glass.css`, loaded after `app.css`.

## The scene
A trader at a desk at night, a big monitor, NinjaTrader next to it. Dark is the only answer. The page is a window:
space outside (the star video), instruments on clear glass in front of it.

## Layers
1. **Sky**: `media/sky.mp4`, fixed behind everything (`.sky`). Black with drifting stars. `js/glass.js` pauses it when the
   tab is hidden, when the viewer prefers reduced motion, and when Settings turns "Moving sky" off.
2. **Glass slabs** (`.lg`): the sidebar and each panel of a page. Almost clear (white 3 to 8 %), a 5px blur so stars
   turn soft behind text, a lit rim (brightest top-left and bottom-right), a soft glow just inside the rim.
   In Chromium the rim also bends what is behind it (`refract(el)` in `js/glass.js`: an SVG displacement map used as
   the backdrop-filter). Other browsers keep the plain blur. It switches itself off if frames get slow.
3. **Glass chips** (`.lg-chip`): glass inside glass, with no backdrop of its own: the selected row, a field, a small card,
   the thumb of a segmented control.
4. **Content that is not glass**: a photo (the Earth), a chart line. It sits in a rounded frame with the same rim.

Do not put a `.lg` inside a `.lg` (a nested backdrop sees nothing). Use `.lg-chip` inside.
Do not wrap everything in a slab: one slab per idea, two or three per page.

## Type
- Family: `var(--ui)` = the system font on Apple devices, Inter elsewhere. No mono in the new pages.
- Numbers: class `num` inside a v3 page: tabular figures, Inter's open digits (`"ss01"`).
- Scale: hero number 40 to 70px / 600 / -0.045em. Title 16px / 600. Body 13.5 to 15px. Small 12 to 13px.
- Sentence case everywhere. No uppercase labels, no letter-spacing, no dots as separators.

## Colour
Only the theme's variables (Settings, `js/theme.js`): `--fg` for type, `--accent` for the one accent, `--pos-green` /
`--neg` for gain and loss.
The accent is the colour of the glass itself: every lit rim (slabs, chips, the map frame, pills, fields) is drawn with
`--rim` (= the accent) and `--rim-hi` (the accent lifted toward white, where the light lands). It is also the active
row icon, the map markers, the chart's cursor and the Flow button (Flow no longer has a colour of its own).
Pick a colour in Settings and the whole shell follows; the Mono preset gives white glass.
Settings can switch the page panels' coloured outline off ("Coloured outlines on panels", `html[data-plain]`):
the panels inside `.main` then keep only a faint white hairline; the sidebar keeps its outline.
Greys are `--ink-2`, `--ink-3`, `--ink-4`: the text colour at 68, 44 and 26 %. Hairlines are `--hair`.
Chart lines are white, not the accent: a red line would read as a loss.
The logo is the real lockup; with a non-default accent its red part is recoloured (`html[data-logo-tint]`).
Flags and instrument marks (`js/marks.js`) keep their own colours.

## Words
Plain and short. Say what the thing is ("Deepest drawdown", "Winning months", "Built before 2023, tested after").
No internal names (legs, v2, round numbers). No hint lines: if a control needs explaining, redesign it.
Where many numbers stand side by side (bar labels, the month grid) they drop the dollar sign; the figure they add up to keeps it.
A backtest is called a backtest: once, small, in the header of "The book" on Home (not under the big number).

## Motion
Ease out, no bounce: `var(--out)`. Slabs rise 10px and fade in once. A chart draws itself once. A range change glides.
Nothing loops except the sky and the small ring on a map marker.

## Building blocks
- `js/timechart.js`: the one interactive chart. Wheel or pinch zooms, drag pans, double-click resets, keys work.
  It reports the window in view and the point under the pointer, so a number next to it can read the chart out.
- `js/earth.js`: the satellite map (NASA Blue Marble by day, city lights by night, the real terminator). Drag, zoom, fly-to.
- `js/sessions.js`: what the two markets are doing now, from the calendar (US and Japanese holidays by rule).
- `js/book.js`: the book's numbers in dollars on the viewer's account and risk level.
- `.seg` segmented control, `.gbtn` round glass button, `.ax-field` a sunk field (a label and a value to type),
  `.ax-tab` a small table (a name and two figures), `.bk-grid` / `.ax-quad` large figures in a grid with hairlines.
- A chart made of boxes instead of a canvas (The Algo): year bars on a zero line, the year names, and under them the
  daily distance below the last high as one SVG path. Both halves share one dollar scale: the grid rows are set in
  proportion from the data. A glass band slides to the year in hand; the same year lights up in the month grid.
- A slab or the map can fill the window (`.is-full`), closed with Esc.

## Layout
Home is one screen with no scrolling on a desktop: sidebar, a centre column (the book above, the world below), and a
side slab (markets, numbers). Wide slabs put the big number beside the chart so the curve keeps its slope.
Under 1180px the side slab drops below; under 860px everything stacks and the sidebar becomes a drawer.

The Algo keeps that skeleton and adds a second act. First screen: what a year pays (the number, four figures, the
account and risk level, the year chart), every month, and a side slab with the strategies inside (a row opens to its
rule), the stress tests and the old book. Below it: built against tested, a simulated year, how it was made, and the
fine print as plain text on the sky. Slabs answer to their own width (container queries), not to the window's.
A reading that changes (a caption, an opened rule) must not move the slabs around it: space is held for it.

## Credits
Sky video: Mixkit (free licence). Earth photos: NASA Visible Earth (public domain), 4096x2048.
