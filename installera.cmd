@echo off
rem Installerar Kursappen: ikon i Start-menyn och pa skrivbordet.
rem Kraver Python 3.10+ och Docker Desktop.
chcp 65001 >nul
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0verktyg\installera.ps1"
pause
