param(
    [ValidateSet('cpu','cuda')][string]$Device = 'cpu',
    [ValidateRange(1024,65535)][int]$Port = 8501,
    [switch]$CheckOnly
)
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$env:PYTHONUTF8 = '1'
$pythonPath = if ($Device -eq 'cuda') { Join-Path $PSScriptRoot '.venv-gpu\Scripts\python.exe' } else { Join-Path $PSScriptRoot '.venv\Scripts\python.exe' }
if (-not (Test-Path -LiteralPath $pythonPath)) { throw 'Project Python environment is missing. See docs/setup.md.' }
$env:MEDDEEP_DEVICE = $Device
& $pythonPath -m scripts.preflight --device $Device
if ($LASTEXITCODE -ne 0) { throw 'Environment check failed. See docs/setup.md.' }
if ($CheckOnly) { exit 0 }
& $pythonPath -m streamlit run workbench.py --server.address 127.0.0.1 --server.port $Port --server.fileWatcherType none --browser.gatherUsageStats false
exit $LASTEXITCODE
