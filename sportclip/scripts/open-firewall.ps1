# Chay PowerShell "Run as administrator"
netsh advfirewall firewall delete rule name="SportClip Web 8080" | Out-Null
netsh advfirewall firewall delete rule name="SportClip HLS 8887" | Out-Null
netsh advfirewall firewall add rule name="SportClip Web 8080" dir=in action=allow protocol=TCP localport=8080 profile=any
netsh advfirewall firewall add rule name="SportClip HLS 8887" dir=in action=allow protocol=TCP localport=8887 profile=any
Write-Host "Da mo inbound TCP 8080 va 8887."
Get-NetFirewallRule -DisplayName "SportClip Web 8080","SportClip HLS 8887" | Format-Table DisplayName, Enabled, Direction, Action
