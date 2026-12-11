$ErrorActionPreference = "Stop"
if (-not (Test-Path ".venv")) { py -m venv .venv }
. .\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
pip install pyinstaller
python -m unittest discover -s tests -v
pyinstaller --noconfirm --clean --windowed --name NexDownloadPro --paths app app/main.py
Write-Host ""
Write-Host "Build output: dist\NexDownloadPro\NexDownloadPro.exe"
Write-Host "aria2c.exe is a separate dependency; install it with scripts\setup_windows.ps1 before running."
