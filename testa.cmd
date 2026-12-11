@echo off
rem Kor samma kontroller som Kursappen och autorattningen pa GitHub, och skriver resultatet.
rem   testa.cmd 05        en ovning
rem   testa.cmd 05 06     flera ovningar
rem   testa.cmd           alla ovningar (tar en stund)
rem Kontrollerna kors i en container, sa ingen Python behovs pa datorn.
chcp 65001 >nul
cd /d "%~dp0"
docker version >nul 2>nul || (echo Docker svarar inte. Starta Docker Desktop och forsok igen. & exit /b 1)
docker build -q -t kursappen-docker verktyg\kontroll >nul || (echo Kunde inte bygga kontrollerna. Kor: docker build -t kursappen-docker verktyg\kontroll & exit /b 1)
docker run --rm -e PYTHONIOENCODING=utf-8 -v "%CD%:/kurs" -v /var/run/docker.sock:/var/run/docker.sock kursappen-docker python /kurs/verktyg/kontroll/kontroll.py %*
