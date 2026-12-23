# Asks for the admin email and password and writes them into .env exactly as typed (setup.bat step 5).
# Docker Compose reads a single-quoted value literally, so $, #, quotes and backslashes keep their meaning.
# The file is UTF-8 without a byte order mark, so Sinhala, Tamil and accented letters survive too.
# -FromEnvironment takes SETUP_ADMIN_EMAIL and SETUP_ADMIN_PASSWORD instead of asking (used by the tests).
param([Parameter(Mandatory = $true)][string]$EnvFile, [switch]$FromEnvironment)
$ErrorActionPreference = 'Stop'

function Get-Problem([string]$Password) {
    if ($Password.Length -lt 12) { return 'Use at least 12 characters.' }
    if ($Password.Contains("'")) { return 'The single quote character cannot be used here.' }
    if ($Password.EndsWith('\')) { return 'It cannot end with a backslash.' }
}

if ($FromEnvironment) {
    $email = $env:SETUP_ADMIN_EMAIL
    $password = $env:SETUP_ADMIN_PASSWORD  # allow-secret
    $problem = Get-Problem $password
    if ($problem) { Write-Host $problem; exit 1 }
} else {
    do {
        $email = (Read-Host '        Admin email').Trim()
    } while ($email.Contains("'"))
    do {
        $secure = Read-Host '        Admin password (12+ characters)' -AsSecureString
        $password = [Runtime.InteropServices.Marshal]::PtrToStringBSTR(  # allow-secret
            [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure))
        $problem = Get-Problem $password
        if ($problem) { Write-Host "        $problem" }
    } while ($problem)
}

$utf8 = New-Object Text.UTF8Encoding($false)
$lines = foreach ($line in [IO.File]::ReadAllLines($EnvFile, $utf8)) {
    if ($line.StartsWith('ADMIN_EMAIL=')) { "ADMIN_EMAIL='" + $email.Trim() + "'" }
    elseif ($line.StartsWith('ADMIN_PASSWORD=')) { "ADMIN_PASSWORD='" + $password + "'" }
    else { $line }
}
[IO.File]::WriteAllLines($EnvFile, [string[]]$lines, $utf8)
