@echo off
title Regional Passport Office (RPO) Chennai - Public Gateway
color 0B
echo =====================================================================
echo   REGIONAL PASSPORT OFFICE (RPO) CHENNAI - PUBLIC WEB GATEWAY
echo   Ministry of External Affairs - Government of India
echo =====================================================================
echo.
echo [1/3] Verifying database integrity...
python -c "import sqlite3; conn = sqlite3.connect('passport_system.db'); c = conn.cursor(); c.execute('SELECT count(*) FROM Application'); print('Database ready. Total Applications:', c.fetchone()[0]); conn.close()"
echo.
echo [2/3] Starting Backend Server (Flask port 5000)...
start /B python app.py
timeout /t 2 /nobreak > nul
echo.
echo [3/3] Generating Public HTTPS Link...
echo =====================================================================
echo  Your Public URL will appear below in 2-3 seconds.
echo  Share this link with anyone - it works on phone, tablet, and PC!
echo  (Keep this black window OPEN to keep the link online)
echo =====================================================================
echo.
ssh -p 443 -o StrictHostKeyChecking=no -R0:localhost:5000 a.pinggy.io
if %errorlevel% neq 0 (
    echo.
    echo Trying fallback tunnel (LocalTunnel)...
    npx -y localtunnel --port 5000
)
pause
