param(
    [string]$CourtId = "court_1",
    [string]$Token = "dev-token-court-1",
    [int]$Duration = 15
)

$body = @{
    court_id     = $CourtId
    stream_token = $Token
    duration     = $Duration
} | ConvertTo-Json

Write-Host "POST /api/v1/clips duration=$Duration"
$resp = Invoke-RestMethod -Uri "http://127.0.0.1:8080/api/v1/clips" -Method POST -ContentType "application/json" -Body $body
$resp | ConvertTo-Json -Depth 6

$out = Join-Path $PSScriptRoot "..\data\last-clip.mp4"
New-Item -ItemType Directory -Force -Path (Split-Path $out) | Out-Null
$tmp = Join-Path $env:TEMP "sportclip-last.mp4"
Invoke-WebRequest -Uri "http://127.0.0.1:8080$($resp.download_url)" -OutFile $tmp -UseBasicParsing
Copy-Item $tmp $out -Force
Write-Host "Saved $tmp"
ffprobe -v error -show_entries format=duration,size -of default=noprint_wrappers=1 $tmp
