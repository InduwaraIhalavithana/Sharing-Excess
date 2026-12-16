@echo off
title Sharing Excess ^| Start
cls
setlocal EnableExtensions
set "ROOT=%~dp0"
cd /d "%ROOT%"

echo.
echo  ============================================================
echo    Sharing Excess v3 ^| Starting
echo  ============================================================
echo.

call :find_docker || goto :fail
if not exist "%ROOT%.env" (
    echo  [!] .env is missing. Double-click setup.bat first.
    goto :fail
)
call :ensure_docker_running || goto :fail
powershell -NoProfile -ExecutionPolicy Bypass -File "%ROOT%scripts\check-project-folder.ps1" || goto :fail

REM -- Port 8200 must be free, unless it is already this project's site.
REM    (Docker prints Unix line endings, which findstr /x never matches, so ask Docker for the container id instead.)
set "SITE_RUNNING="
for /f %%i in ('docker compose ps -q --status running web 2^>nul') do set "SITE_RUNNING=1"
if not defined SITE_RUNNING (
    netstat -ano 2>nul | findstr /L ":8200 " | findstr /L "LISTENING" >nul
    if not errorlevel 1 (
        echo  [!] Port 8200 is used by another program. Close it, then try again.
        goto :fail
    )
)

echo  Starting the site, background jobs, database, Redis, styles and mail inbox ^(Docker^)...
docker compose up -d --wait db redis mailpit web worker beat css
if errorlevel 1 (
    echo.
    echo  [!] Something did not start. To see why, run in this folder:
    echo        docker compose logs web
    goto :fail
)

echo.
echo  ============================================================
echo    Sharing Excess is running.
echo.
echo    Website      :  http://localhost:8200
echo    Mail inbox   :  http://localhost:8203   ^(sign-up codes land here^)
echo    Health       :  http://localhost:8200/health/
echo.
echo    Double-click stop-services.bat to stop everything.
echo  ============================================================
echo.
if /i "%~1"=="/q" exit /b 0
start "" "http://localhost:8200/"
pause
exit /b 0

:fail
echo.
if /i not "%~1"=="/q" pause
exit /b 1

:find_docker
where docker >nul 2>&1 && exit /b 0
if exist "%LOCALAPPDATA%\Programs\DockerDesktop\resources\bin\docker.exe" (
    set "PATH=%LOCALAPPDATA%\Programs\DockerDesktop\resources\bin;%PATH%"
    exit /b 0
)
if exist "%ProgramFiles%\Docker\Docker\resources\bin\docker.exe" (
    set "PATH=%ProgramFiles%\Docker\Docker\resources\bin;%PATH%"
    exit /b 0
)
echo  [!] Docker Desktop was not found. Install it from https://www.docker.com/products/docker-desktop/
exit /b 1

:ensure_docker_running
docker info >nul 2>&1 && exit /b 0
echo  Docker Desktop is not running. Starting it...
if exist "%LOCALAPPDATA%\Programs\DockerDesktop\Docker Desktop.exe" (
    start "" "%LOCALAPPDATA%\Programs\DockerDesktop\Docker Desktop.exe"
) else (
    start "" "%ProgramFiles%\Docker\Docker\Docker Desktop.exe"
)
for /l %%i in (1,1,60) do (
    ping -n 3 127.0.0.1 >nul
    docker info >nul 2>&1 && exit /b 0
)
echo  [!] Docker Desktop did not start within two minutes. Start it by hand, then try again.
exit /b 1
