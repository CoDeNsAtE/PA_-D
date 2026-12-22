<#
  stop_tunnel.ps1 - Stop SSH tunnel launched by start_tunnel.ps1 and clean state JSON.
#>
$ErrorActionPreference = 'Stop'
$kit = Split-Path -Parent $MyInvocation.MyCommand.Path
$envFile = Join-Path $kit '.env'

$cfg = @{}
if (Test-Path $envFile) {
  Get-Content $envFile -Encoding UTF8 | ForEach-Object {
    if ($_ -match '^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*)$') { $cfg[$matches[1]] = $matches[2].Trim() }
  }
}
$hostIp     = if ($cfg['VB_REMOTE_HOST']) { $cfg['VB_REMOTE_HOST'] } else { '172.16.108.251' }
$user       = if ($cfg['VB_REMOTE_USER']) { $cfg['VB_REMOTE_USER'] } else { 'yjs26216899' }
$vbHome     = if ($cfg['VB_HOME'])        { $cfg['VB_HOME'] }        else { Join-Path $kit 'vbhome' }
$localPort  = if ($cfg['VB_LOCAL_PORT'])  { [int]$cfg['VB_LOCAL_PORT'] } else { 65458 }
$remotePort = if ($cfg['VB_REMOTE_PORT']) { [int]$cfg['VB_REMOTE_PORT'] } else { $localPort }

$stateDir  = Join-Path $vbHome 'state'
$statePath = Join-Path $stateDir ("state-" + $user + '@' + $hostIp + '_' + $remotePort + '.json')

$tunnelPid = 0
if (Test-Path $statePath) {
  try { $s = Get-Content $statePath -Raw | ConvertFrom-Json; if ($s.tunnel_pid) { $tunnelPid = [int]$s.tunnel_pid } } catch {}
}
foreach ($line in (netstat -ano | Select-String (':' + $localPort + '\s'))) {
  $f = ($line.ToString().Trim() -split '\s+')
  if ($f.Count -ge 5 -and $f[3] -eq 'LISTENING' -and $f[1] -match (':' + $localPort + '$')) { $tunnelPid = [int]$f[4] }
}

if ($tunnelPid -ne 0) {
  $proc = Get-Process -Id $tunnelPid -ErrorAction SilentlyContinue
  if ($proc -and $proc.ProcessName -eq 'ssh') {
    Write-Host ("[..] Stopping ssh tunnel pid $tunnelPid")
    Stop-Process -Id $tunnelPid -Force -ErrorAction SilentlyContinue
  } else {
    Write-Host ("[!] pid $tunnelPid is not ssh; skipped") -ForegroundColor Yellow
  }
} else {
  Write-Host "[i] No tunnel listening on 127.0.0.1:$localPort"
}

if (Test-Path $statePath) { Remove-Item $statePath -Force; Write-Host "[state] Removed $statePath" }
Write-Host "[ok] Done" -ForegroundColor Green
