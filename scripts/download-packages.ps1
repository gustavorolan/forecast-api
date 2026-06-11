# Baixa wheels Linux (cp312) para build Docker offline.
# Execute na raiz do projeto: .\scripts\download-packages.ps1

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$Dest = Join-Path $Root "packages"

New-Item -ItemType Directory -Force -Path $Dest | Out-Null

Write-Host "Baixando dependencias para $Dest ..."
Write-Host "(wheels manylinux cp312 — usados pelo Dockerfile)" -ForegroundColor DarkGray

python -m pip download `
    --dest $Dest `
    --platform manylinux_2_28_x86_64 `
    --python-version 312 `
    --implementation cp `
    --abi cp312 `
    --only-binary=:all: `
    psycopg2-binary `
    "fastapi>=0.110" `
    "uvicorn[standard]>=0.27" `
    toto-2

$count = (Get-ChildItem $Dest -Filter "*.whl").Count
Write-Host ""
Write-Host "Concluido: $count wheels em packages/" -ForegroundColor Green
Write-Host "Proximo passo: docker compose up --build"
