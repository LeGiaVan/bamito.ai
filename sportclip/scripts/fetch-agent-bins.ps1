$ErrorActionPreference = "Stop"
$bin = Join-Path $PSScriptRoot "..\apps\agent\bin"
New-Item -ItemType Directory -Force -Path $bin | Out-Null
$bin = (Resolve-Path $bin).Path

$mtxZip = Join-Path $env:TEMP "mediamtx-win.zip"
$mtxUrl = "https://github.com/bluenviron/mediamtx/releases/download/v1.21.4/mediamtx_v1.21.4_windows_amd64.zip"
Write-Host "MediaMTX $mtxUrl"
Invoke-WebRequest -Uri $mtxUrl -OutFile $mtxZip -UseBasicParsing
$mtxDir = Join-Path $env:TEMP "mediamtx-win"
if (Test-Path $mtxDir) { Remove-Item $mtxDir -Recurse -Force }
Expand-Archive -Path $mtxZip -DestinationPath $mtxDir -Force
Copy-Item (Join-Path $mtxDir "mediamtx.exe") (Join-Path $bin "mediamtx.exe") -Force

$cfUrl = "https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-windows-amd64.exe"
Write-Host "cloudflared $cfUrl"
Invoke-WebRequest -Uri $cfUrl -OutFile (Join-Path $bin "cloudflared.exe") -UseBasicParsing

$ffmpeg = (Get-Command ffmpeg -ErrorAction SilentlyContinue).Source
if (-not $ffmpeg) {
    $env:Path = [System.Environment]::GetEnvironmentVariable("Path", "Machine") + ";" + [System.Environment]::GetEnvironmentVariable("Path", "User")
    $ffmpeg = (Get-Command ffmpeg -ErrorAction SilentlyContinue).Source
}
if (-not $ffmpeg) { throw "Khong tim thay ffmpeg.exe tren PATH" }
Write-Host "ffmpeg $ffmpeg"
Copy-Item $ffmpeg (Join-Path $bin "ffmpeg.exe") -Force

Get-ChildItem $bin | Select-Object Name, Length
