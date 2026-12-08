$ErrorActionPreference = "Stop"
$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $projectRoot

python -m PyInstaller `
    --noconfirm `
    --clean `
    --windowed `
    --name AmbulanceDispatchDemo `
    --hidden-import winsdk.windows.devices.geolocation `
    --add-data "database\schema.sql;database" `
    main.py

if ($LASTEXITCODE -ne 0) {
    exit $LASTEXITCODE
}

Write-Output "Build complete: dist\AmbulanceDispatchDemo\AmbulanceDispatchDemo.exe"
