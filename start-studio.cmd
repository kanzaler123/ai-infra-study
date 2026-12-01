@echo off
cd /d "%~dp0"
echo Starting AI Infra x Agent Infra Study Studio on http://127.0.0.1:4322 ...
start "" "http://127.0.0.1:4322"
node studio/server.mjs
pause
