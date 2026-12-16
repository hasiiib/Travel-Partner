@echo off
rem Travel Partner: one command to set up, start and open the app (Windows).
rem   Double-click this file, or run  .\start.bat  in a terminal.
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\quickstart.ps1"
if errorlevel 1 pause
