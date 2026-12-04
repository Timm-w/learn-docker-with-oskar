@echo off
rem Startar Kursappen utan att installera den (med ett fonster som visar vad den gor).
rem Vill du ha en ikon i Start-menyn? Dubbelklicka pa installera.cmd i stallet.
chcp 65001 >nul
cd /d "%~dp0"
where py >nul 2>nul && (py -3 verktyg\kursappen\app.py %*) || (python verktyg\kursappen\app.py %*)
pause
