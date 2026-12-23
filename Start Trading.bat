@echo off
rem ONE CLICK = everything for trading: R|Trader Pro (Rithmic plug-in), NinjaTrader (opens its last workspace with the
rem FlowBridge chart), Edge Lab (local server) and Flow in the browser. Put a shortcut to this file on the desktop.
title Start Trading
cd /d "%~dp0"
echo Updating code...
git pull

rem 1) R|Trader Pro (needed for "Rithmic plug-in mode") - found wherever it is installed
set "RTP="
for /r "C:\Program Files (x86)\Rithmic" %%f in ("Rithmic Trader Pro.exe") do if exist "%%f" set "RTP=%%f"
if not defined RTP for /r "C:\Program Files\Rithmic" %%f in ("Rithmic Trader Pro.exe") do if exist "%%f" set "RTP=%%f"
if defined RTP ( tasklist | find /i "Rithmic Trader Pro" >nul || start "" "%RTP%" ) else echo R^|Trader Pro not found - start it by hand.

rem 2) NinjaTrader (reopens the last saved workspace; the connection connects by itself if "Connect on startup" is on)
tasklist | find /i "NinjaTrader.exe" >nul || start "" "C:\Program Files\NinjaTrader 8\bin\NinjaTrader.exe"

rem 3) Edge Lab server in its own minimized window, then Flow in the browser
netstat -ano | find ":3007" | find "LISTENING" >nul || start "Edge Lab" /min cmd /c "cd /d trading-bot\edge-lab && npm start"
timeout /t 6 >nul
start "" "http://localhost:3007/flow/index.html"
echo.
echo All started. Log in to R^|Trader Pro if it asks, then wait for NinjaTrader to go green.
timeout /t 10 >nul
