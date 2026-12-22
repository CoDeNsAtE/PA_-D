<#
  Usage: .\vb.ps1 <virtuoso-bridge subcommand> [...]
  Example:
    .\vb.ps1 status
    .\vb.ps1 doctor
    .\vb.ps1 license
    .\vb.ps1 eval "(getCurrentTime)"
    .\vb.ps1 load .\my_script.il
#>
param([Parameter(ValueFromRemainingArguments = $true)][string[]]$CliArgs)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $MyInvocation.MyCommand.Path

# 1. Load optional overrides from local .env
$envFile = Join-Path $root '.env'
$cfg = @{}
if (Test-Path $envFile) {
  Get-Content $envFile -Encoding UTF8 | ForEach-Object {
    if ($_ -match '^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*)$') { $cfg[$matches[1]] = $matches[2].Trim() }
  }
}

# 2. Locate Python interpreter (prefer kit-local .venv)
$py = Join-Path $root '.venv\Scripts\python.exe'
if (-not (Test-Path $py)) { throw "Python venv not found: $py" }

# 3. Locate virtuoso-bridge src repo
$repoCandidates = @(
  $env:VB_REPO,
  $cfg['VB_REPO'],
  (Join-Path $root 'vb-repo'),
  'C:/Users/23093/Documents/dsh/vb-repo'
)
$repo = $null
foreach ($cand in $repoCandidates) {
  if ($cand -and (Test-Path (Join-Path $cand 'src'))) { $repo = $cand; break }
}
if (-not $repo) {
  throw "virtuoso-bridge repo not found. Clone https://github.com/Arcadia-1/virtuoso-bridge-lite.git into $root\vb-repo or set VB_REPO in .env"
}

$env:PYTHONPATH = "$repo/src"
if ($env:PYTHONPATH_EXTRA) { $env:PYTHONPATH = "$env:PYTHONPATH;$env:PYTHONPATH_EXTRA" }

Push-Location $root
try {
  & $py "$root/vb.py" @CliArgs
  exit $LASTEXITCODE
} finally { Pop-Location }
