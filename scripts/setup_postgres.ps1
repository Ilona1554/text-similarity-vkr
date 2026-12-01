# Создание роли и базы данных PostgreSQL для проекта TextSim.
#
# Запуск (из корня проекта):
#   .\scripts\setup_postgres.ps1
# Скрипт спросит пароль суперпользователя postgres и больше ничего не потребует.
#
# Если пароль уже в переменной окружения:
#   $env:PGPASSWORD="..."; .\scripts\setup_postgres.ps1

[CmdletBinding()]
param(
    [string]$PgSuperUser = "postgres",
    [string]$PgHost = "127.0.0.1",
    [int]$PgPort = 5432,
    [string]$Database = "textsim",
    [string]$DbUser = "textsim",
    [string]$DbPassword = "textsim_dev_2026",
    [string]$PsqlPath = ""
)

$ErrorActionPreference = "Stop"
$env:PYTHONIOENCODING = "utf-8"

$Root = Split-Path -Parent $PSScriptRoot

# --- поиск psql.exe ---
if (-not $PsqlPath) {
    $candidates = @(
        "D:\Program Files\PostgreSQL\17\bin\psql.exe",
        "D:\Program Files\PostgreSQL\16\bin\psql.exe",
        "D:\Program Files\PostgreSQL\15\bin\psql.exe",
        "C:\Program Files\PostgreSQL\17\bin\psql.exe",
        "C:\Program Files\PostgreSQL\16\bin\psql.exe",
        "C:\Program Files\PostgreSQL\15\bin\psql.exe"
    )
    $PsqlPath = $candidates | Where-Object { Test-Path $_ } | Select-Object -First 1
}
if (-not $PsqlPath) {
    $cmd = Get-Command psql.exe -ErrorAction SilentlyContinue
    if ($cmd) { $PsqlPath = $cmd.Source }
}
if (-not $PsqlPath) {
    throw "psql.exe не найден. Укажите путь явно: -PsqlPath 'D:\...\bin\psql.exe'"
}

Write-Host "psql: $PsqlPath"

# --- пароль суперпользователя ---
if (-not $env:PGPASSWORD) {
    $secure = Read-Host "Пароль пользователя '$PgSuperUser'" -AsSecureString
    $bstr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure)
    try {
        $env:PGPASSWORD = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($bstr)
    }
    finally {
        [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($bstr)
    }
}

function Invoke-Psql {
    param(
        [string]$DatabaseName = "postgres",
        [Parameter(Mandatory = $true)][string]$Sql
    )
    $output = & $PsqlPath -U $PgSuperUser -h $PgHost -p $PgPort -d $DatabaseName `
        -v ON_ERROR_STOP=1 -X -q -t -A -c $Sql 2>&1
    if ($LASTEXITCODE -ne 0) {
        throw "Ошибка psql: $output"
    }
    return ($output | Out-String).Trim()
}

# --- проверка подключения ---
try {
    $version = Invoke-Psql -Sql "select version();"
    Write-Host "Подключение установлено: $($version.Substring(0, [Math]::Min(60, $version.Length)))..." -ForegroundColor Green
}
catch {
    Write-Host "Не удалось подключиться к PostgreSQL." -ForegroundColor Red
    Write-Host $_.Exception.Message -ForegroundColor Red
    Write-Host "Проверьте: сервис запущен, хост/порт верны, пароль пользователя $PgSuperUser правильный." -ForegroundColor Yellow
    exit 1
}

# --- роль ---
$roleExists = Invoke-Psql -Sql "select 1 from pg_roles where rolname = '$DbUser';"
if ($roleExists -eq "1") {
    Invoke-Psql -Sql "alter role $DbUser with login createdb password '$DbPassword';" | Out-Null
    Write-Host "Роль $DbUser уже существует — пароль и права обновлены."
}
else {
    Invoke-Psql -Sql "create role $DbUser with login createdb password '$DbPassword';" | Out-Null
    Write-Host "Роль $DbUser создана."
}

# --- база данных ---
$dbExists = Invoke-Psql -Sql "select 1 from pg_database where datname = '$Database';"
if ($dbExists -eq "1") {
    Write-Host "База $Database уже существует."
}
else {
    Invoke-Psql -Sql "create database $Database owner $DbUser encoding 'UTF8';" | Out-Null
    Write-Host "База $Database создана."
}
Invoke-Psql -Sql "grant all privileges on database $Database to $DbUser;" | Out-Null

# --- .env ---
$envFile = Join-Path $Root ".env"
if (-not (Test-Path $envFile)) {
    Copy-Item (Join-Path $Root ".env.example") $envFile
}
$url = "postgres://${DbUser}:${DbPassword}@${PgHost}:${PgPort}/${Database}"
$content = Get-Content $envFile -Raw
if ($content -match "(?m)^DATABASE_URL=.*$") {
    $content = $content -replace "(?m)^DATABASE_URL=.*$", "DATABASE_URL=$url"
}
else {
    $content = $content.TrimEnd() + "`r`nDATABASE_URL=$url`r`n"
}
[System.IO.File]::WriteAllText($envFile, $content, (New-Object System.Text.UTF8Encoding($false)))
Write-Host "DATABASE_URL записан в .env"

# --- миграции и демо-данные ---
$python = Join-Path $Root ".venv\Scripts\python.exe"
if (Test-Path $python) {
    Push-Location $Root
    try {
        Write-Host "Применяю миграции..."
        & $python main.py migrate
        if ($LASTEXITCODE -ne 0) { throw "migrate завершился с ошибкой" }

        Write-Host "Создаю демонстрационных пользователей..."
        & $python main.py seed_roles

        $vendor = & $python manage.py shell -c "from django.db import connection; print(connection.vendor, connection.settings_dict['NAME'])"
        Write-Host "Django использует: $vendor" -ForegroundColor Green
    }
    finally {
        Pop-Location
    }
}
else {
    Write-Host "Не найден .venv\Scripts\python.exe — миграции пропущены." -ForegroundColor Yellow
}

Write-Host ""
Write-Host "Готово. Параметры подключения:" -ForegroundColor Green
Write-Host "  host=$PgHost port=$PgPort db=$Database user=$DbUser password=$DbPassword"
Write-Host "  DATABASE_URL=$url"
