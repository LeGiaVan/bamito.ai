param(
    [Parameter(Mandatory = $true)][string]$HostName,
    [string]$User = "ubuntu",
    [string]$Key = "",
    [string]$Domain = ""
)

$ErrorActionPreference = "Stop"
$root = Resolve-Path (Join-Path $PSScriptRoot "..\..")
$ssh = @()
if ($Key) { $ssh += "-i", $Key }
$ssh += "-o", "StrictHostKeyChecking=accept-new"
$target = "${User}@${HostName}"

Write-Host "Upload $root -> ${target}:~/sportclip"
ssh @ssh $target "mkdir -p ~/sportclip"
# tar over ssh so Windows path / ARM host stay simple
tar -C $root --exclude dist --exclude space-dist --exclude data --exclude .git -cf - . |
    ssh @ssh $target "tar -C ~/sportclip -xf -"

$remote = "cd ~/sportclip && sudo DOMAIN='$Domain' sh deploy/oracle/install.sh"
Write-Host $remote
ssh @ssh -t $target $remote
Write-Host "Xong. Health: http://${HostName}:8080/api/v1/health"
