<#
  start_tunnel.ps1 - Launch detached SSH tunnel to EDA server and write virtuoso-bridge state JSON.
  Supports 172.16.108.252 (mst003) and 172.16.108.251 (mst002) via local .env config.
#>
$ErrorActionPreference = 'Stop'
$kit = Split-Path -Parent $MyInvocation.MyCommand.Path
$envFile = Join-Path $kit '.env'
if (-not (Test-Path $envFile)) {
  throw "Missing .env file. Copy .env.example to .env first."
}

$cfg = @{}
Get-Content $envFile -Encoding UTF8 | ForEach-Object {
  if ($_ -match '^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*)$') { $cfg[$matches[1]] = $matches[2].Trim() }
}

$hostIp     = if ($cfg['VB_REMOTE_HOST']) { $cfg['VB_REMOTE_HOST'] } else { '172.16.108.251' }
$user       = if ($cfg['VB_REMOTE_USER']) { $cfg['VB_REMOTE_USER'] } else { 'yjs26216899' }
$sshCfg     = if ($cfg['VB_SSH_CONFIG'])  { $cfg['VB_SSH_CONFIG'] }  else { Join-Path $kit 'ssh_config' }
$vbHome     = if ($cfg['VB_HOME'])        { $cfg['VB_HOME'] }        else { Join-Path $kit 'vbhome' }
$localPort  = if ($cfg['VB_LOCAL_PORT'])  { [int]$cfg['VB_LOCAL_PORT'] } else { 65458 }
$remotePort = if ($cfg['VB_REMOTE_PORT']) { [int]$cfg['VB_REMOTE_PORT'] } else { $localPort }
$clientId   = if ($cfg['VB_CLIENT_ID'])   { $cfg['VB_CLIENT_ID'] }   else { $env:USERNAME }
$sshExe     = 'C:\Windows\System32\OpenSSH\ssh.exe'

if ($cfg['VB_ENDPOINT_HOST']) {
  $endpointHost = $cfg['VB_ENDPOINT_HOST']
} elseif ($hostIp -eq '172.16.108.251') {
  $endpointHost = 'mst002'
} elseif ($hostIp -eq '172.16.108.252') {
  $endpointHost = 'mst003'
} else {
  $endpointHost = $hostIp
}

$stateDir     = Join-Path $vbHome 'state'
$statePath    = Join-Path $stateDir ("state-" + $user + '@' + $hostIp + '_' + $remotePort + '.json')
$defaultSetup = "/home/$user/.virtuoso-bridge/virtuoso_bridge_$user/$clientId/virtuoso_bridge/virtuoso_setup.il"
$defaultIdent = "/home/$user/.virtuoso-bridge/virtuoso_bridge_$user/$clientId/virtuoso_bridge/daemon_identity.txt"

function Get-ListenerPid([int]$p) {
  $found = 0
  foreach ($line in (netstat -ano | Select-String (':' + $p + '\s'))) {
    $f = ($line.ToString().Trim() -split '\s+')
    if ($f.Count -ge 5 -and $f[3] -eq 'LISTENING' -and $f[1] -match (':' + $p + '$')) { $found = [int]$f[4] }
  }
  return $found
}

function Get-OldState {
  if (-not (Test-Path $statePath)) { return $null }
  try { return (Get-Content $statePath -Raw | ConvertFrom-Json) } catch { return $null }
}

function Write-State([int]$tunnelPid) {
  $old = Get-OldState
  $setupPath = if ($old -and $old.setup_path) { $old.setup_path } else { $defaultSetup }
  $identPath = if ($old -and $old.identity_path) { $old.identity_path } else { $defaultIdent }
  $state = [ordered]@{
    mode                     = 'remote'
    port                     = $localPort
    remote_port              = $remotePort
    tunnel_pid               = $tunnelPid
    target                   = "$user@$hostIp" + ':' + $remotePort
    remote_user              = $user
    remote_host              = $hostIp
    daemon_host              = $hostIp
    deploy_host              = $hostIp
    gui_host                 = $hostIp
    spectre_host             = $hostIp
    daemon_endpoint_hostname = $endpointHost
    setup_path               = $setupPath
    identity_path            = $identPath
    profile                  = $null
    started_at               = [DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds() / 1000.0
  }
  New-Item -ItemType Directory -Force -Path $stateDir | Out-Null
  # Must write UTF-8 WITHOUT BOM for Python json.load
  $json = $state | ConvertTo-Json -Depth 4
  [System.IO.File]::WriteAllText($statePath, $json, [System.Text.UTF8Encoding]::new($false))
  Write-Host ("[state] " + $statePath)
}

Write-Host "== PA_-D virtuoso-bridge tunnel: $user@$hostIp ($endpointHost) local:$localPort -> remote:$remotePort ==" -ForegroundColor Cyan

$listenPid = Get-ListenerPid $localPort
if ($listenPid -ne 0) {
  $procName = (Get-Process -Id $listenPid -ErrorAction SilentlyContinue).ProcessName
  if ($procName -ne 'ssh') {
    Write-Host ("[ERROR] Port $localPort is occupied by pid $listenPid ($procName), not ssh.") -ForegroundColor Red
    exit 1
  }
  Write-Host ("[ok] Tunnel already running: ssh pid $listenPid on 127.0.0.1:$localPort (reused)") -ForegroundColor Green
  Write-State $listenPid
  exit 0
}

$errFile = Join-Path $kit 'tunnel_err.txt'
$outFile = Join-Path $kit 'tunnel_out.txt'
if (Test-Path $errFile) { Remove-Item $errFile -Force -ErrorAction SilentlyContinue }
$launchCmd = '"' + $sshExe + '" -F "' + $sshCfg + '" -E "' + $errFile + '" -o BatchMode=yes -o ExitOnForwardFailure=yes -o ServerAliveInterval=15 -o ServerAliveCountMax=3 -o TCPKeepAlive=yes -N -L 127.0.0.1:' + $localPort + ':127.0.0.1:' + $remotePort + ' ' + $user + '@' + $hostIp
$procId = 0
try {
  $res = Invoke-CimMethod -ClassName Win32_Process -MethodName Create -Arguments @{ CommandLine = $launchCmd }
  if ($res.ReturnValue -eq 0 -and $res.ProcessId) { $procId = [int]$res.ProcessId }
  else { Write-Host ("[!] WMI launch failed (ReturnValue=" + $res.ReturnValue + "), falling back to Start-Process") -ForegroundColor Yellow }
} catch {
  Write-Host ("[!] WMI unavailable (" + $_.Exception.Message + "), falling back to Start-Process") -ForegroundColor Yellow
}
if ($procId -eq 0) {
  $sshArgs = @('-F', $sshCfg, '-E', $errFile, '-o', 'BatchMode=yes', '-o', 'ExitOnForwardFailure=yes', '-N',
               '-L', ($localPort.ToString() + ':127.0.0.1:' + $remotePort), "$user@$hostIp")
  $proc = Start-Process -FilePath $sshExe -ArgumentList $sshArgs -WindowStyle Hidden -PassThru -RedirectStandardOutput $outFile -RedirectStandardError (Join-Path $kit 'tunnel_err2.txt')
  $procId = $proc.Id
}
Write-Host ("[..] Started ssh pid $procId, waiting for port $localPort...")

$deadline = (Get-Date).AddSeconds(30)
$listenPid = 0
while ((Get-Date) -lt $deadline) {
  Start-Sleep -Milliseconds 300
  $listenPid = Get-ListenerPid $localPort
  if ($listenPid -ne 0) { break }
  if ((Get-Process -Id $procId -ErrorAction SilentlyContinue) -eq $null) { break }
}

if ($listenPid -eq 0) {
  Write-Host "[ERROR] Tunnel failed to start." -ForegroundColor Red
  if (Test-Path $errFile) { Get-Content $errFile | ForEach-Object { Write-Host ("  ssh: " + $_) } }
  exit 1
}

Write-Host ("[ok] Tunnel ready: ssh pid $listenPid  127.0.0.1:$localPort -> ${hostIp}:127.0.0.1:$remotePort") -ForegroundColor Green
Write-State $listenPid
Write-Host ""
Write-Host "Next step: in Virtuoso CIW run:" -ForegroundColor Cyan
Write-Host ('  load("' + $defaultSetup + '")') -ForegroundColor Yellow
Write-Host "Then verify with: .\vb.ps1 status" -ForegroundColor Cyan
exit 0
