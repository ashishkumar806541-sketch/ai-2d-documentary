# SecretDoc 33 Video Factory — Windows install check
$ErrorActionPreference = "Continue"

Write-Host "== SecretDoc 33 Video Factory setup ==" -ForegroundColor Yellow

$python = Get-Command python -ErrorAction SilentlyContinue
if (-not $python) {
    Write-Host "Python nahi mila. Install karo:  winget install Python.Python.3.12" -ForegroundColor Red
    Write-Host "Phir PowerShell band karke dobara kholo aur ye script phir chalao."
    exit 1
}
python --version

$ffmpeg = Get-Command ffmpeg -ErrorAction SilentlyContinue
if (-not $ffmpeg) {
    Write-Host "ffmpeg nahi mila. Install karo:  winget install Gyan.FFmpeg" -ForegroundColor Red
    Write-Host "Phir PowerShell band karke dobara kholo aur ye script phir chalao."
    exit 1
}
ffmpeg -version | Select-Object -First 1

Write-Host "Python packages install ho rahe hain..."
python -m pip install --upgrade pip
python -m pip install -r requirements.txt

New-Item -ItemType Directory -Force -Path "projects" | Out-Null

Write-Host ""
Write-Host "Setup ho gaya!" -ForegroundColor Green
Write-Host "Ab is folder me Claude Code kholo:  claude"
Write-Host "Phir bolo:  /new-video Nokia kyun haara? 8"
Write-Host "Exact voice sync ke liye optional:  pip install -r requirements-whisper.txt"
