@echo off
setlocal
cd /d "%~dp0"

py -3 --version >nul 2>&1
if not errorlevel 1 (
    set "RUNNER=py -3"
) else (
    python --version >nul 2>&1
    if errorlevel 1 (
        echo Python 3 non trovato. Installalo prima di avviare l'aggregatore.
        pause
        exit /b 1
    )
    set "RUNNER=python"
)

if "%~1"=="" (
    %RUNNER% -m fm27_xml_aggregator.gui --lang it
) else (
    %RUNNER% -m fm27_xml_aggregator.gui --lang it "%~1"
)
set "RESULT=%ERRORLEVEL%"
if not "%RESULT%"=="0" pause
exit /b %RESULT%
