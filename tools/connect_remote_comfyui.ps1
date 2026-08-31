param(
    [Parameter(Mandatory = $true)]
    [string]$HostName,
    [int]$SshPort = 22,
    [string]$UserName = "root",
    [int]$LocalPort = 8188,
    [int]$RemotePort = 8188
)

$ErrorActionPreference = "Stop"
$url = "http://127.0.0.1:$LocalPort"

Write-Host "Remote ComfyUI will be available at $url"
Write-Host "Enter the SSH password when prompted. Keep this window open."
Start-Process $url

& ssh `
    -N `
    -o ServerAliveInterval=30 `
    -o ServerAliveCountMax=3 `
    -o ExitOnForwardFailure=yes `
    -L "${LocalPort}:127.0.0.1:${RemotePort}" `
    -p $SshPort `
    "${UserName}@${HostName}"
