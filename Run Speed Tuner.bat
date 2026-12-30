@echo off
setlocal EnableDelayedExpansion
title Sophia Speed Tuner
REM Speed Tuner (sophia_speed.py): tries faster settings for each part of the
REM wait before Sophia speaks, and checks they don't cost accuracy.
REM Takes about an hour. Changes nothing. Close Sophia first, and don't run it
REM alongside a training run or a version test.

cd /d "%~dp0"
REM Uses the sophia-env that Start Sophia.bat creates next to this file; falls
REM back to an older shared venv if that is what this machine has.
set "PY=%~dp0sophia-env\Scripts\python.exe"
if not exist "%PY%" set "PY=%USERPROFILE%\open-webui-env\Scripts\python.exe"
set "PYTHONUTF8=1"
set "PYTHONIOENCODING=utf-8"

if not exist "%PY%" (
    echo [ERROR] No Python environment found. Run Start Sophia.bat once first - it sets one up.
    pause
    exit /b 1
)

echo Checking Ollama...
set "OLLAMA_STATUS="
curl -s -o NUL -w "%%{http_code}" http://127.0.0.1:11434/api/tags > "%TEMP%\sophia_ollama_check.txt" 2>NUL
set /p OLLAMA_STATUS=<"%TEMP%\sophia_ollama_check.txt"
if not "!OLLAMA_STATUS!"=="200" (
    echo Ollama not responding - starting it...
    set "OLLAMA_FLASH_ATTENTION=1"
    set "OLLAMA_KV_CACHE_TYPE=q8_0"
    start "" /min ollama serve
    for /L %%i in (1,1,30) do (
        if not "!OLLAMA_STATUS!"=="200" (
            timeout /t 2 /nobreak >NUL
            curl -s -o NUL -w "%%{http_code}" http://127.0.0.1:11434/api/tags > "%TEMP%\sophia_ollama_check.txt" 2>NUL
            set /p OLLAMA_STATUS=<"%TEMP%\sophia_ollama_check.txt"
        )
    )
)
if not "!OLLAMA_STATUS!"=="200" (
    echo Ollama never came up after ~60s. Start it yourself and run this again.
    pause
    exit /b 1
)

echo.
"%PY%" -u sophia_speed.py

echo.
for /f "delims=" %%F in ('dir /b /ad /od "speed_runs" 2^>NUL') do set "LATEST=%%F"
if defined LATEST if exist "speed_runs\!LATEST!\REPORT.md" (
    echo Opening speed_runs\!LATEST!\REPORT.md - tell Claude the Speed Tuner finished.
    start "" notepad "speed_runs\!LATEST!\REPORT.md"
)
pause
