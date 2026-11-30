
$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

$ProjectRoot = Split-Path -Parent $PSScriptRoot
$Timestamp = Get-Date -Format "yyyyMMdd_HHmmss"
$UniqueId = [guid]::NewGuid().ToString("N").Substring(0, 8)

$BackupDir = Join-Path $env:USERPROFILE "FlotivoBackups\prod\backup_${Timestamp}_${UniqueId}"

$DbFile = Join-Path $BackupDir "database.dump"
$MediaFile = Join-Path $BackupDir "media.tar.gz"
$ManifestFile = Join-Path $BackupDir "manifest.json"
$IncompleteFile = Join-Path $BackupDir "_NIEKOMPLETNY.txt"

$TempDump = "/tmp/flotivo_${UniqueId}.dump"
$MediaVolume = "fleet-management-system_media_prod_data"

$DbContainerId = ""

New-Item -ItemType Directory -Force -Path $BackupDir | Out-Null
Set-Content -Path $IncompleteFile -Value "Backup niekompletny"

Push-Location $ProjectRoot

try {
    Write-Host "[1/5] Sprawdzanie PostgreSQL..."

    $DbContainerId = (
        docker compose -f docker-compose.prod.yml ps -q db
    ).Trim()

    if ($LASTEXITCODE -ne 0 -or !$DbContainerId) {
        throw "PostgreSQL nie jest uruchomiony."
    }

    docker volume inspect $MediaVolume *> $null

    if ($LASTEXITCODE -ne 0) {
        throw "Nie znaleziono wolumenu media."
    }

    Write-Host "[2/5] Tworzenie kopii bazy..."

    $DumpCommand = 'set -eu; export PGPASSWORD="$POSTGRES_PASSWORD"; pg_dump -w -h 127.0.0.1 -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Fc -f "$1"; test -s "$1"; pg_restore --list "$1" > /dev/null'

    docker compose -f docker-compose.prod.yml exec -T db `
        sh -c $DumpCommand sh $TempDump

    if ($LASTEXITCODE -ne 0) {
        throw "Blad pg_dump."
    }

    docker cp "${DbContainerId}:${TempDump}" $DbFile

    if ($LASTEXITCODE -ne 0) {
        throw "Blad kopiowania bazy."
    }

    Write-Host "[3/5] Tworzenie kopii dokumentow..."

    docker run --rm --network none `
        --mount "type=volume,source=$MediaVolume,target=/source,readonly" `
        --mount "type=bind,source=$BackupDir,target=/backup" `
        python:3.13-slim `
        tar -czf /backup/media.tar.gz -C /source .

    if ($LASTEXITCODE -ne 0) {
        throw "Blad kopiowania dokumentow."
    }

    Write-Host "[4/5] Sprawdzanie archiwow..."

    docker run --rm --network none `
        --mount "type=bind,source=$BackupDir,target=/backup,readonly" `
        postgres:17 `
        pg_restore --list /backup/database.dump | Out-Null

    if ($LASTEXITCODE -ne 0) {
        throw "Nieprawidlowy backup PostgreSQL."
    }

    docker run --rm --network none `
        --mount "type=bind,source=$BackupDir,target=/backup,readonly" `
        python:3.13-slim `
        tar -tzf /backup/media.tar.gz | Out-Null

    if ($LASTEXITCODE -ne 0) {
        throw "Nieprawidlowe archiwum media."
    }

    Write-Host "[5/5] Zapisywanie manifestu..."

    $Manifest = [ordered]@{
        application = "Flotivo"
        environment = "production"
        created_utc = (Get-Date).ToUniversalTime().ToString("o")
        database_sha256 = (Get-FileHash $DbFile -Algorithm SHA256).Hash
        media_sha256 = (Get-FileHash $MediaFile -Algorithm SHA256).Hash
    }

    $Manifest | ConvertTo-Json |
        Set-Content -Path $ManifestFile -Encoding UTF8

    Remove-Item $IncompleteFile

    Write-Host ""
    Write-Host "BACKUP ZAKONCZONY POMYSLNIE"
    Write-Host "Folder: $BackupDir"

    Get-ChildItem $BackupDir |
        Select-Object Name, Length
}
finally {
    if ($DbContainerId) {
        docker exec $DbContainerId rm -f $TempDump *> $null
    }

    Pop-Location
}
