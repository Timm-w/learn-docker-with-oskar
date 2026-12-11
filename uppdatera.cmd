@echo off
rem Hamtar lararens uppdateringar till din fork utan merge-konflikter. Ditt arbete vinner vid krock.
chcp 65001 >nul
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0verktyg\uppdatera.ps1"
pause
