param(
    [string]$Video = "",
    [int]$Courts = 3
)

$ErrorActionPreference = "Stop"
$env:Path = [System.Environment]::GetEnvironmentVariable("Path", "Machine") + ";" + [System.Environment]::GetEnvironmentVariable("Path", "User")

if (-not $Video) {
    $candidates = @(
        "D:\bamito.ai\demo.mp4",
        "D:\bamito.ai\sportclip-demo\sample_court.mp4"
    )
    $Video = $candidates | Where-Object { Test-Path $_ } | Select-Object -First 1
}
if (-not $Video) {
    throw "Khong tim thay video mau. Truyen -Video duong-dan.mp4"
}

$tokens = @{
    1 = "dev-token-court-1"
    2 = "dev-token-court-2"
    3 = "dev-token-court-3"
}

Write-Host "Nguon: $Video"
for ($i = 1; $i -le $Courts; $i++) {
    $path = "court_$i"
    $token = $tokens[$i]
    $url = "srt://127.0.0.1:8890?streamid=publish:${path}:publisher:${token}&pkt_size=1316"
    Write-Host "Publish $path"
    Start-Process -FilePath "ffmpeg" -ArgumentList @(
        "-hide_banner", "-loglevel", "warning", "-re", "-stream_loop", "-1",
        "-fflags", "+genpts", "-i", $Video,
        "-c:v", "libx264", "-preset", "ultrafast", "-tune", "zerolatency",
        "-pix_fmt", "yuv420p", "-g", "30", "-bf", "0",
        "-c:a", "aac", "-ac", "2", "-ar", "44100",
        "-f", "mpegts", $url
    ) -WindowStyle Minimized
}

Write-Host "Da mo $Courts tien trinh FFmpeg. Dong cua so ffmpeg de dung."
Write-Host "HLS: http://127.0.0.1:8887/court_1/index.m3u8?user=player&pass=dev-token-court-1"
Write-Host "Web: http://127.0.0.1:8080"
