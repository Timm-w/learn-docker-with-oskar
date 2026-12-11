@echo off
rem Forsta uppdateringen: for elever vars repo inte har uppdatera.cmd an.
rem Ladda ner filen fran lararens repo pa GitHub (eller fa den av lararen) och dubbelklicka.
rem Sparar ditt arbete, hamtar lararens senaste version (dina svar vinner vid krock),
rem pushar och installerar Kursappen och Python. Sedan racker uppdatera.cmd i repomappen.
chcp 65001 >nul
rem Kor fran en kopia i TEMP, sa att git kan skriva over filen i repot medan den kor
if /i not "%~2"=="--fran-temp" (
  copy /y "%~f0" "%TEMP%\uppdatera-forsta-gangen.cmd" >nul
  call "%TEMP%\uppdatera-forsta-gangen.cmd" "%~dp0." --fran-temp
  exit /b
)
setlocal
set "START=%~1"
set "LARARE=https://github.com/OskarRayFrayssinet/learn-docker-with-oskar.git"

rem Hitta repot: mappen filen ligger i, eller de vanliga platserna
set "REPO="
for %%M in ("%START%" "%START%\learn-docker-with-oskar" "C:\github-repos\learn-docker-with-oskar" "%USERPROFILE%\github-repos\learn-docker-with-oskar" "%USERPROFILE%\learn-docker-with-oskar" "%USERPROFILE%\Documents\learn-docker-with-oskar" "%USERPROFILE%\Documents\GitHub\learn-docker-with-oskar" "%USERPROFILE%\source\repos\learn-docker-with-oskar" "%USERPROFILE%\Desktop\learn-docker-with-oskar") do (
  if not defined REPO if exist "%%~M\.git" if exist "%%~M\01-hej-docker" set "REPO=%%~M"
)
if not defined REPO (
  echo Hittar inte din mapp learn-docker-with-oskar.
  echo Lagg den har filen i din repomapp och dubbelklicka igen, eller racka upp handen.
  pause
  exit /b 1
)
cd /d "%REPO%"
echo Repo: %CD%
where git >nul 2>nul || (echo Git ar inte installerat. Racka upp handen. & pause & exit /b 1)

rem Vet git inte vem du ar? Anvand ditt Windows-namn (bara i det har repot).
git config user.email >nul 2>nul || (git config user.name "%USERNAME%" & git config user.email "%USERNAME%@users.noreply.github.com")

echo.
echo == Sparar ditt arbete
git merge --abort >nul 2>nul
git add -A -- . ":(exclude)uppdatera-forsta-gangen.cmd"
git commit -q -m "Mitt arbete innan uppdatering fran lararen" >nul 2>nul

rem En nedladdad kopia av den har filen i repot skulle stoppa hamtningen (den finns i lararens repo)
git ls-files --error-unmatch uppdatera-forsta-gangen.cmd >nul 2>nul || del /q "uppdatera-forsta-gangen.cmd" >nul 2>nul

echo == Hamtar fran lararen
git pull --no-rebase --no-edit -X ours "%LARARE%" main
if errorlevel 1 (
  git merge --abort >nul 2>nul
  echo Det gick inte att hamta lararens version. Ditt arbete ar sparat. Racka upp handen.
  pause
  exit /b 1
)
git remote get-url upstream >nul 2>nul || git remote add upstream "%LARARE%"

echo == Skickar till din fork
git push -q origin HEAD

echo == Installerar Kursappen och Python
powershell -NoProfile -ExecutionPolicy Bypass -File "%REPO%\verktyg\installera.ps1"
echo.
echo Klart. Nasta gang: dubbelklicka pa uppdatera.cmd i repomappen.
pause
