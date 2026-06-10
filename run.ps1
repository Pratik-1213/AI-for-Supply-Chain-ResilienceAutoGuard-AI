# AutoGuard AI — one-command launcher (Windows PowerShell)
# Starts the FastAPI backend and the Vite frontend in separate windows.

$ErrorActionPreference = "Stop"
$root = $PSScriptRoot

Write-Host "AutoGuard AI — starting platform..." -ForegroundColor Cyan

# --- Backend ---
$backend = Join-Path $root "backend"
$venvPy = Join-Path $backend ".venv\Scripts\python.exe"

if (-not (Test-Path $venvPy)) {
    Write-Host "Creating Python venv + installing dependencies..." -ForegroundColor Yellow
    python -m venv (Join-Path $backend ".venv")
    & $venvPy -m pip install --upgrade pip
    & $venvPy -m pip install -r (Join-Path $backend "requirements.txt")
}

# Seed data if not present
if (-not (Test-Path (Join-Path $backend "data\suppliers.json"))) {
    Write-Host "Seeding synthetic data + training models..." -ForegroundColor Yellow
    Push-Location $backend; & $venvPy -m app.seed; Pop-Location
}

Write-Host "Launching backend on http://localhost:8000 ..." -ForegroundColor Green
Start-Process powershell -ArgumentList "-NoExit", "-Command",
    "Set-Location '$backend'; & '$venvPy' -m uvicorn app.main:app --reload --port 8000"

# --- Frontend ---
$frontend = Join-Path $root "frontend"
if (-not (Test-Path (Join-Path $frontend "node_modules"))) {
    Write-Host "Installing frontend dependencies..." -ForegroundColor Yellow
    Push-Location $frontend; npm install; Pop-Location
}

Write-Host "Launching frontend on http://localhost:5173 ..." -ForegroundColor Green
Start-Process powershell -ArgumentList "-NoExit", "-Command",
    "Set-Location '$frontend'; npm run dev"

Start-Sleep -Seconds 3
Write-Host ""
Write-Host "AutoGuard AI is starting up!" -ForegroundColor Cyan
Write-Host "  Dashboard : http://localhost:5173" -ForegroundColor White
Write-Host "  API docs  : http://localhost:8000/docs" -ForegroundColor White
