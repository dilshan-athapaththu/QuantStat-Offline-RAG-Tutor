@echo off
cd /d "%~dp0"
start "QuantStatServer" /min streamlit run app.py --server.headless true
timeout /t 5 /nobreak >nul
start /wait "" msedge --app=http://localhost:8501 --user-data-dir="%TEMP%\QuantStatApp"
taskkill /FI "WINDOWTITLE eq QuantStatServer*" /T /F >nul 2>&1