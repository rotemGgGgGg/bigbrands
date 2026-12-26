# For the Claude Code chat on Rotem's PC: build and install Flow.exe

Context: Flow (`trading-bot/edge-lab/public/flow`) is the user's live order-flow trading platform. It connects to
NinjaTrader's FlowBridge (`trading-bot/flow/FlowBridge.cs`, websocket 127.0.0.1:8765+) and can place real orders on Apex
accounts. `trading-bot/flow-desktop` wraps the SAME Flow, 1:1, in an Electron window. It was built and checked in the cloud
(Flow loads, logos load, WebGL available). Your job is to build it on Windows and make it the one-click start.

Rules: do not change how Flow looks or trades. Do not touch NinjaTrader settings, accounts or FlowBridge properties.
No secrets anywhere. Never `git reset`. Ask before installing anything other than npm packages in flow-desktop.

## Steps
1. `cd C:\Users\User\bigbrands` then `git pull`.
2. `cd trading-bot\flow-desktop` then `npm install` (downloads Electron, ~100 MB).
3. Self-check: `set FLOW_SHOT=%TEMP%\flow.png` then `npm start`. It must print
   `FLOW_SELFCHECK {"title":"Flow","canvas":true,"gpu":true} root=C:\Users\User\bigbrands\trading-bot\edge-lab\public`.
   Open the png and check it looks like Flow in the browser. Then `set FLOW_SHOT=` (clear it).
4. `npm start` with NinjaTrader + FlowBridge running: the status must go to connected and ticks must move.
   Compare side by side with `http://localhost:3007/flow/index.html` in the browser for a minute: same data, same speed or better.
5. `npm run dist`. Run `dist\Flow Setup 1.0.0.exe` (one click install, creates the desktop shortcut "Flow").
   If Windows SmartScreen warns (the exe is not signed): "More info" -> "Run anyway".
6. `Start Trading.bat` (repo root) already opens `%LOCALAPPDATA%\Programs\Flow\Flow.exe` when it exists. Run it once
   and confirm: R|Trader -> NinjaTrader -> Flow.exe, no browser, no Edge Lab server window.
7. Tell the user: Flow's own settings (theme, drawings, favourites, Allowed accounts in the panel) start from defaults
   in the app once; set them again there. ARM stays off until they press it.
8. Report back: the self-check line, whether live data flowed, and any error text.

## Updating later
`git pull` is enough for Flow changes (the app reads the repo folder). Rebuild (`npm run dist`) only when
`flow-desktop/main.js` or `package.json` change.
