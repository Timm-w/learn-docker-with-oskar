@echo off
rem Kor samma kontroller som Kursappen och autorattningen pa GitHub, och skriver resultatet.
rem   testa.cmd 05        en ovning
rem   testa.cmd 05 06     flera ovningar
rem   testa.cmd           alla ovningar (tar en stund)
chcp 65001 >nul
cd /d "%~dp0"
set PYTHONIOENCODING=utf-8
set "KURSPYTHON=%LOCALAPPDATA%\KursappenDocker\python\python.exe"
if exist "%KURSPYTHON%" goto kor
where py >nul 2>nul && (set "KURSPYTHON=py") && goto kor
echo Hittar inte Python. Kor installera.cmd forst.
exit /b 1
:kor
"%KURSPYTHON%" verktyg\kursappen\app.py --testa %*
