@echo off
echo =====================================================================
echo   REGIONAL PASSPORT OFFICE (RPO) CHENNAI - VERIFICATION SYSTEM
echo   Ministry of External Affairs - Government of India
echo =====================================================================
echo.
echo [1/2] Verifying database integrity...
python -c "import sqlite3; conn = sqlite3.connect('passport_system.db'); c = conn.cursor(); c.execute('SELECT count(*) FROM Application'); print('Database ready. Total Applications:', c.fetchone()[0]); conn.close()"
echo.
echo [2/2] Launching Sovereign Portal at http://127.0.0.1:5000...
start http://127.0.0.1:5000
python app.py
pause
