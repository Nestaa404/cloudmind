@echo off
echo Starting CloudMind...
echo.

REM Start Telegram Bot
echo [1/2] Starting Telegram Bot...
cd /d %~dp0\bot
start "CloudMind Bot" cmd /k python main.py

REM Wait for bot to initialize
timeout /t 3 /nobreak >nul

REM Start Flask web server
echo [2/2] Starting Flask web server...
cd /d %~dp0\web
start "CloudMind Web" cmd /k python app.py

echo.
echo CloudMind started!
echo Bot: CloudMind Bot window
echo Web: CloudMind Web window
echo URL: https://cloudmind.my.id
timeout /t 3
exit
