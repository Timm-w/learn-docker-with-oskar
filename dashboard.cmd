@echo off
rem Startar Kursappen (i sin container) och oppnar den i webblasaren.
rem Har du inte installerat den? Dubbelklicka pa installera.cmd.
chcp 65001 >nul
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0verktyg\bakgrund.ps1" -Oppna
