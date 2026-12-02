$ErrorActionPreference = "Stop"

Set-Location $PSScriptRoot

$Python = ".\.venv\Scripts\python.exe"
$AppName = "AfterHours Server"

if (-not (Test-Path $Python)) {
    throw "Virtual environment is missing."
}

if (-not (Test-Path "cloudflared.exe")) {
    throw "cloudflared.exe is missing."
}

Write-Host "Building AfterHours Server..." -ForegroundColor Cyan

$BuildArgs = @(
    "--onefile"
    "--console"
    "--noconfirm"
    "--name=$AppName"
    "--add-binary=cloudflared.exe;."
    "--hidden-import=engineio.async_drivers.threading"
    "--hidden-import=simple_websocket"
)

if (Test-Path "icon.ico") {
    $BuildArgs += "--icon=icon.ico"
}

$BuildArgs += "server.py"

& $Python -m PyInstaller @BuildArgs

if ($LASTEXITCODE -ne 0) {
    throw "Build failed."
}

Write-Host ""
Write-Host "Build successful!" -ForegroundColor Green
Write-Host "Output: dist\$AppName.exe"