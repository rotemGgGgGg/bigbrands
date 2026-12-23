@echo off
rem One click: get the latest code and put FlowBridge into NinjaTrader (it compiles it by itself).
cd /d C:\Users\User\bigbrands
git pull
copy /Y "trading-bot\flow\FlowBridge.cs" "%USERPROFILE%\Documents\NinjaTrader 8\bin\Custom\Indicators\FlowBridge.cs"
echo.
echo Done. In NinjaTrader: open the NinjaScript Editor once and press F5 if the chart does not pick it up.
pause
