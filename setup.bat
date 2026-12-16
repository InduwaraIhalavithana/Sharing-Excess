@echo off
title Sharing Excess ^| Setup
cls
setlocal EnableExtensions
set "ROOT=%~dp0"
cd /d "%ROOT%"

echo.
echo  ============================================================
echo    Sharing Excess v3 ^| One-time setup
echo  ============================================================
echo.

call :find_docker || goto :fail
call :ensure_docker_running || goto :fail
powershell -NoProfile -ExecutionPolicy Bypass -File "%ROOT%scripts\check-project-folder.ps1" || goto :fail

echo  [1/5] Settings file...
if exist "%ROOT%.env" (
    echo        .env already exists, left as it is.
) else (
    powershell -NoProfile -ExecutionPolicy Bypass -Command ^
      "$rng = [Security.Cryptography.RandomNumberGenerator]::Create();" ^
      "function New-Secret([int]$n) { $b = New-Object byte[] $n; $rng.GetBytes($b); ([Convert]::ToBase64String($b)).TrimEnd('=').Replace('+','-').Replace('/','_') }" ^
      "(Get-Content '%ROOT%.env.example') -replace '^SECRET_KEY=$', ('SECRET_KEY=' + (New-Secret 48)) -replace '^POSTGRES_PASSWORD=$', ('POSTGRES_PASSWORD=' + (New-Secret 18)) | Set-Content -Encoding ascii '%ROOT%.env'"
    if errorlevel 1 goto :fail
    echo        Created .env with new random secrets.
)

:build
echo  [2/5] Building the app image ^(the first time takes several minutes^)...
docker compose build web || goto :fail

echo  [3/5] Starting the database, Redis and the local mail inbox...
docker compose up -d --wait db redis mailpit || goto :fail

echo  [4/5] Database, districts, push keys, translations and styles...
docker compose run --rm web sh -c "python manage.py migrate --noinput && python manage.py load_districts && python manage.py vapid_keys && python manage.py compilemessages -v0 && tailwindcss -i static/src/app.css -o static/css/app.css --minify" || goto :fail

echo  [5/5] Admin account...
REM -- One admin only: if the site already has one (for example moved from v2), keep it and ask nothing.
docker compose run --rm web python manage.py create_admin --exists 2>nul
if not errorlevel 1 goto :finished
findstr /r /c:"^ADMIN_PASSWORD=..*" "%ROOT%.env" >nul 2>&1
if not errorlevel 1 goto :make_admin
if /i "%~1"=="/q" (
    echo        Skipped: set ADMIN_EMAIL and ADMIN_PASSWORD in .env, then run setup.bat again.
    goto :finished
)
echo.
echo        The site has one admin account. Choose its email and password now
echo        ^(the password is saved only in your local .env file^).
powershell -NoProfile -ExecutionPolicy Bypass -Command ^
  "$email = Read-Host '        Admin email';" ^
  "do { $s = Read-Host '        Admin password (12+ characters)' -AsSecureString; $p = [Runtime.InteropServices.Marshal]::PtrToStringAuto([Runtime.InteropServices.Marshal]::SecureStringToBSTR($s)) } while ($p.Length -lt 12);" ^
  "(Get-Content '%ROOT%.env') -replace '^ADMIN_EMAIL=.*$', ('ADMIN_EMAIL=' + $email.Trim()) -replace '^ADMIN_PASSWORD=.*$', ('ADMIN_PASSWORD=' + $p) | Set-Content -Encoding ascii '%ROOT%.env'"
if errorlevel 1 goto :fail
:make_admin
docker compose run --rm web python manage.py create_admin || goto :fail

:finished
echo.
echo  Setup finished. Double-click start-services.bat to start the site.
echo.
if /i not "%~1"=="/q" pause
exit /b 0

:fail
echo.
echo  [!] Setup stopped. Read the message above.
if /i not "%~1"=="/q" pause
exit /b 1

REM -- Docker's command-line tool: on PATH, or where Docker Desktop installs it.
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

REM -- Start Docker Desktop if needed and wait up to two minutes for it.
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
