@echo off
chcp 65001 >nul
cd /d "%~dp0"
if exist "dist\CompetitorMonitor.exe" (
    start "" "dist\CompetitorMonitor.exe"
) else (
    echo Файл dist\CompetitorMonitor.exe не найден. Сначала выполните: python build.py
    pause
)
