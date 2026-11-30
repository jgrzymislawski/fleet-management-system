
$ErrorActionPreference = "Stop"

Set-Location (Resolve-Path (Join-Path $PSScriptRoot "..")).Path

$envPath = Join-Path (Get-Location) "backend\.env.production"
$lines = [System.IO.File]::ReadAllLines($envPath)

$passwordLines = @($lines | Where-Object {
    $_ -match '^POSTGRES_PASSWORD='
})

$userLines = @($lines | Where-Object {
    $_ -match '^POSTGRES_USER='
})

if ($passwordLines.Count -ne 1 -or $userLines.Count -ne 1) {
    throw "Nieprawidlowa konfiguracja PostgreSQL."
}

$dbUser = $userLines[0] -replace '^POSTGRES_USER=', ''

if ($dbUser -notmatch '^[A-Za-z_][A-Za-z0-9_]*$') {
    throw "Nieprawidlowa nazwa uzytkownika PostgreSQL."
}

$running = @(docker compose -f docker-compose.prod.yml ps --services --status running)

if ($LASTEXITCODE -ne 0 -or $running -notcontains "db") {
    throw "Baza PostgreSQL musi byc uruchomiona."
}

if ($running -contains "backend") {
    throw "Zatrzymaj najpierw backend produkcyjny."
}

# Generowanie losowego hasla
$bytes = New-Object byte[] 32
$rng = [System.Security.Cryptography.RandomNumberGenerator]::Create()
$rng.GetBytes($bytes)
$rng.Dispose()

$newPassword = [Convert]::ToBase64String($bytes).
    TrimEnd('=').
    Replace('+','-').
    Replace('/','_')

# Przygotowanie zmiany w .env.production
$newLines = @(
    $lines | ForEach-Object {
        if ($_ -match '^POSTGRES_PASSWORD=') {
            "POSTGRES_PASSWORD=$newPassword"
        } else {
            $_
        }
    }
)

$encoding = [System.Text.UTF8Encoding]::new($false)

# Zapis nowej konfiguracji
[System.IO.File]::WriteAllLines(
    $envPath,
    [string[]]$newLines,
    $encoding
)

# Zmiana hasla w istniejacej bazie
$sql = "ALTER ROLE `"$dbUser`" WITH PASSWORD '$newPassword';"

try {
    $sql | docker compose -f docker-compose.prod.yml exec -T db sh -c 'PGPASSWORD="$POSTGRES_PASSWORD" psql -X -w -h 127.0.0.1 -U "$POSTGRES_USER" -d "$POSTGRES_DB" -v ON_ERROR_STOP=1'

    if ($LASTEXITCODE -ne 0) {
        throw "Zmiana hasla w PostgreSQL nie powiodla sie."
    }
}
catch {
    [System.IO.File]::WriteAllLines(
        $envPath,
        [string[]]$lines,
        $encoding
    )
    throw
}

$newPassword = $null
$sql = $null

Write-Host "Haslo PostgreSQL zmienione."
Write-Host "Odtwarzanie kontenera bazy..."

docker compose -f docker-compose.prod.yml up -d --no-deps --force-recreate db

if ($LASTEXITCODE -ne 0) {
    throw "Haslo zmienione, ale nie udalo sie odtworzyc kontenera."
}

Write-Host "Konfiguracja zostala zaktualizowana."
