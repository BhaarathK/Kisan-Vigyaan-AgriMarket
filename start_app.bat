@echo off
title KISAN VIGYAAN + AgriMarket
echo Starting Backend (FastAPI on port 8000)...
start "Kisan AgriMarket Backend" cmd /k "cd /d %~dp0 && .venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000"

echo Starting Frontend (Port 5173)...
start "Kisan AgriMarket Frontend" cmd /k "cd /d %~dp0 && .tools\node-v22.14.0-win-x64\node.exe server.mjs"

echo Open http://localhost:5173/ in your browser.
pause
