# Сборка TextSimModel.exe (Windows)
# Запуск из корня проекта: .\desktop\build_exe.ps1
$ErrorActionPreference = "Stop"

$root = Split-Path $PSScriptRoot -Parent
Set-Location $root

python -m pip install --upgrade pyinstaller
if ($LASTEXITCODE -ne 0) { throw "Не удалось установить PyInstaller (проверьте интернет)" }

$model = (Resolve-Path "model1.pkl").Path
$metrics = (Resolve-Path "metrics.json").Path

# UPX сильно уменьшает размер (319 МБ → ~72 МБ); если не установлен — сборка всё равно пройдёт
$upx = Get-ChildItem "$env:LOCALAPPDATA\Microsoft\WinGet\Packages" -Recurse -Filter upx.exe -ErrorAction SilentlyContinue |
    Select-Object -First 1
$upxArgs = @()
if ($upx) { $upxArgs = @("--upx-dir", $upx.DirectoryName) }

$pyArgs = @(
    "-m", "PyInstaller",
    "--noconfirm", "--clean", "--onefile", "--windowed",
    "--name", "TextSimModel",
    "--add-data", "$model;.",
    "--add-data", "$metrics;.",
    "--paths", ".",
    "--exclude-module", "PIL",
    "--exclude-module", "pandas",
    "--exclude-module", "matplotlib",
    "--exclude-module", "torch",
    "--exclude-module", "transformers",
    "--exclude-module", "datasets",
    "--exclude-module", "playwright",
    "--exclude-module", "fitz",
    "--exclude-module", "pymupdf",
    "--exclude-module", "django",
    "--exclude-module", "pytest",
    "--exclude-module", "IPython",
    "--distpath", "dist_desktop",
    "--workpath", "build_desktop",
    "--specpath", "build_desktop"
) + $upxArgs + @("desktop\app.py")

& python @pyArgs
if ($LASTEXITCODE -ne 0) { throw "Сборка PyInstaller завершилась ошибкой" }
if (-not (Test-Path "dist_desktop\TextSimModel.exe")) { throw "EXE не создан" }

New-Item -ItemType Directory -Force -Path "..\dist" | Out-Null
Copy-Item "dist_desktop\TextSimModel.exe" "..\dist\TextSimModel.exe" -Force
Get-FileHash "..\dist\TextSimModel.exe" -Algorithm SHA256 |
    ForEach-Object { $_.Hash } |
    Out-File "..\dist\TextSimModel.exe.sha256" -Encoding ascii

$size = [math]::Round((Get-Item "..\dist\TextSimModel.exe").Length / 1MB, 1)
Write-Host "Готово: ..\dist\TextSimModel.exe ($size МБ)"
