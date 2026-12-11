$ErrorActionPreference = "Stop"
Write-Host "NexDownload Pro setup" -ForegroundColor Cyan

if (-not (Get-Command py -ErrorAction SilentlyContinue)) {
  throw "Python 3.11+ is required. Install it from https://www.python.org/downloads/windows/ and enable Add Python to PATH."
}

if (-not (Get-Command aria2c -ErrorAction SilentlyContinue)) {
  if (Get-Command winget -ErrorAction SilentlyContinue) {
    Write-Host "Installing aria2 download engine with winget..."
    winget install --id aria2.aria2 -e --accept-package-agreements --accept-source-agreements
  } else {
    throw "aria2c was not found and winget is unavailable. Install aria2 for Windows and add aria2c.exe to PATH."
  }
}

if (-not (Get-Command aria2c -ErrorAction SilentlyContinue)) {
  Write-Host "aria2 may have just been installed. Close and reopen PowerShell, then run this script again."
  exit 1
}

if (-not (Test-Path ".venv")) { py -m venv .venv }
. .\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Write-Host "Setup complete. Run: .\.venv\Scripts\python.exe app\main.py" -ForegroundColor Green
