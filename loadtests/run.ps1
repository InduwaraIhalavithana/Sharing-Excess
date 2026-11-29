# Load test on a throwaway copy of the stack (its own database, removed afterwards). Your local data is not touched.
#   powershell -ExecutionPolicy Bypass -File loadtests\run.ps1
$ErrorActionPreference = "Stop"
Set-Location (Split-Path $PSScriptRoot -Parent)
$compose = @("compose", "-p", "se-load", "-f", "compose.yaml", "-f", "loadtests/compose.load.yaml", "--profile", "prodlike")
$out = Join-Path $PWD "loadtests/out"
New-Item -ItemType Directory -Force $out | Out-Null
try {
    docker @compose up -d --build --wait db redis mailpit web
    docker @compose exec -T web sh -c "python manage.py load_districts && python manage.py seed_demo && python manage.py loadtest --setup /app/loadtests/out/loadtest.json"
    docker @compose up -d --build app ws proxy
    Start-Sleep -Seconds 8
    docker run --rm --network se-load_default -v "${out}:/data" -v "$((Join-Path $PWD 'loadtests/k6')):/scripts" `
        grafana/k6:1.8.3 run --summary-export /data/summary.json /scripts/load.js
    docker @compose exec -T web python manage.py loadtest --check /app/loadtests/out/loadtest.json
}
finally {
    docker @compose down -v --remove-orphans
}
