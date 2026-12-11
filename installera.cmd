@echo off
rem Installerar Kursappen: ikon i Start-menyn och pa skrivbordet.
rem Kraver bara Docker Desktop och git. Kursappen kors i en container.
chcp 65001 >nul
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0verktyg\installera.ps1"
pause
