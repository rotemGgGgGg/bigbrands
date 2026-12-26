# Flow desktop (Flow.exe)

The same Flow (`trading-bot/edge-lab/public/flow`), 1:1, in its own Windows window: no browser, no Edge Lab server window.
- Reads Flow's files straight from the repo (`%USERPROFILE%\bigbrands\trading-bot\edge-lab\public`), so `git pull` updates
  the app without rebuilding. If that folder is missing it uses the copy packed inside the exe.
- Speed settings: no slow-down when the window is behind another one (background throttling off), GPU forced on
  (GPU blocklist ignored, GPU rasterization, zero-copy).
- Keys: F11 full screen, F5 / Ctrl+R reload, F12 developer tools. One copy at a time; window size and position remembered.
- Port 3017 on 127.0.0.1 only (internal). FlowBridge ports are unchanged (8765 ...).
- Flow's saved settings (theme, drawings, favourites) live per app: the exe starts with defaults once.
- Self-check: `set FLOW_SHOT=%TEMP%\flow.png` then `npm start` - saves a screenshot and prints FLOW_SELFCHECK, then quits.

## Build on the PC (Windows, Node 20+)
    cd C:\Users\User\bigbrands\trading-bot\flow-desktop
    npm install
    npm start                      (try it without building)
    npm run dist                   (dist\Flow Setup 1.0.0.exe = installer with a desktop shortcut, dist\Flow-portable.exe)
`Start Trading.bat` opens Flow.exe when it finds it (installed, or dist\win-unpacked), otherwise the old way.
