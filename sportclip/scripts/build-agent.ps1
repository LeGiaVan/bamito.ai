$ErrorActionPreference = "Stop"
$env:Path = [System.Environment]::GetEnvironmentVariable("Path", "Machine") + ";" + [System.Environment]::GetEnvironmentVariable("Path", "User")
$root = Resolve-Path (Join-Path $PSScriptRoot "..")
$agent = Join-Path $root "apps\agent"
$outDir = Join-Path $root "dist"
New-Item -ItemType Directory -Force -Path $outDir | Out-Null

Push-Location $agent
try {
    go mod tidy
    $env:GOOS = "windows"
    $env:GOARCH = "amd64"
    $env:CGO_ENABLED = "0"
    go build -ldflags "-s -w" -o (Join-Path $outDir "SportClip-Setup.exe") .
} finally {
    Pop-Location
}
Get-Item (Join-Path $outDir "SportClip-Setup.exe") | Select-Object FullName, Length
