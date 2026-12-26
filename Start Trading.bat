@echo off
rem ONE CLICK = everything for trading: R|Trader Pro (Rithmic plug-in), NinjaTrader (opens its last workspace with the
rem FlowBridge chart), Edge Lab (local server) and Flow in the browser. Put a shortcut to this file on the desktop.
title Start Trading
cd /d "%~dp0"
rem (no git pull here: a batch file must not update itself while it runs - update with git pull in CMD)

rem 1) R|Trader Pro (needed for "Rithmic plug-in mode") - found wherever it is installed
set "RTP=C:\Program Files (x86)\Rithmic\Rithmic Trader Pro\Rithmic Trader Pro.exe"
if not exist "%RTP%" for /r "C:\Program Files (x86)\Rithmic" %%f in (*Trader*Pro*.exe) do set "RTP=%%~f"
if not exist "%RTP%" set "RTP="
set "WAITRT="
if defined RTP ( tasklist | find /i "Rithmic Trader Pro" >nul || ( start "" "%RTP%" & set "WAITRT=1" ) ) else echo R^|Trader Pro not found - start it by hand.
rem NinjaTrader connects through R|Trader (plug-in mode): give R|Trader time to log in first
if defined WAITRT ( echo Waiting 25 s for R^|Trader Pro to log in... & timeout /t 25 >nul )

rem 2) NinjaTrader (reopens the last saved workspace; the connection connects by itself if "Connect on startup" is on)
tasklist | find /i "NinjaTrader.exe" >nul || start "" "C:\Program Files\NinjaTrader 8\bin\NinjaTrader.exe"

rem 3) Flow: the desktop app (Flow.exe) if it is built/installed, otherwise the old way (Edge Lab server + browser)
set "FLOWEXE=%LOCALAPPDATA%\Programs\flow-desktop\Flow.exe"
if not exist "%FLOWEXE%" set "FLOWEXE=%LOCALAPPDATA%\Programs\Flow\Flow.exe"
if not exist "%FLOWEXE%" set "FLOWEXE=%~dp0trading-bot\flow-desktop\dist\win-unpacked\Flow.exe"
if exist "%FLOWEXE%" ( start "" "%FLOWEXE%" ) else (
  netstat -ano | find ":3007" | find "LISTENING" >nul || start "Edge Lab" /min cmd /c "cd /d trading-bot\edge-lab && npm start"
  timeout /t 6 >nul
  start "" "http://localhost:3007/flow/index.html"
)
echo.
echo All started. Log in to R^|Trader Pro if it asks, then wait for NinjaTrader to go green.
timeout /t 10 >nul
