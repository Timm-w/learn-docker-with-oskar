@echo off
rem Startar Kursappen (i sin container) och oppnar den i webblasaren.
rem Har du inte installerat den? Dubbelklicka pa installera.cmd.
chcp 65001 >nul
cd /d "%~dp0"
where py >nul 2>nul && (py -3 verktyg\kursappen\app.py %*) || (python verktyg\kursappen\app.py %*)
pause
