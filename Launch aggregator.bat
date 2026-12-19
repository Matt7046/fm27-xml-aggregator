@echo off
setlocal
cd /d "%~dp0"

py -3 --version >nul 2>&1
if not errorlevel 1 (
    set "RUNNER=py -3"
) else (
    python --version >nul 2>&1
    if errorlevel 1 (
        echo Python 3 was not found. Install it before running the aggregator.
        pause
        exit /b 1
    )
    set "RUNNER=python"
)

if "%~1"=="" (
    %RUNNER% -m fm27_xml_aggregator.gui --lang en
) else (
    %RUNNER% -m fm27_xml_aggregator.gui --lang en "%~1"
)
set "RESULT=%ERRORLEVEL%"
if not "%RESULT%"=="0" pause
exit /b %RESULT%
