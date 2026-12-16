@echo off
title Sharing Excess ^| Stop
cls
setlocal EnableExtensions
set "ROOT=%~dp0"
cd /d "%ROOT%"

echo.
echo  ============================================================
echo    Sharing Excess v3 ^| Stopping
echo  ============================================================
echo.

where docker >nul 2>&1 || set "PATH=%LOCALAPPDATA%\Programs\DockerDesktop\resources\bin;%ProgramFiles%\Docker\Docker\resources\bin;%PATH%"
docker info >nul 2>&1
if errorlevel 1 (
    echo  Docker Desktop is not running, so Sharing Excess is already stopped.
    goto :done
)

powershell -NoProfile -ExecutionPolicy Bypass -File "%ROOT%scripts\check-project-folder.ps1"
if errorlevel 1 goto :done

echo  Stopping the site, database, Redis and mail inbox ^(your data is kept^)...
docker compose stop
if errorlevel 1 (
    echo  [!] Docker could not stop everything. Read the message above.
    goto :done
)

netstat -ano 2>nul | findstr /L ":8200 " | findstr /L "LISTENING" >nul
if errorlevel 1 (
    echo  All Sharing Excess services stopped.
) else (
    echo  [!] Something else is still using port 8200.
)

:done
echo.
if /i not "%~1"=="/q" pause
exit /b 0
