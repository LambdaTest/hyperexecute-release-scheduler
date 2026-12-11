param([switch]$Verify)
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
if (!$env:LT_USERNAME -or !$env:LT_ACCESS_KEY) { throw 'Set LT_USERNAME and LT_ACCESS_KEY from your TestMu account.' }
Get-Command python3 -ErrorAction Stop | Out-Null
$cache = Join-Path $env:LOCALAPPDATA 'HyperExecuteSample'
New-Item -ItemType Directory -Force $cache | Out-Null
$cli = Join-Path $cache 'hyperexecute.exe'
if (!(Test-Path $cli)) {
    $temp = Join-Path $cache ([guid]::NewGuid().ToString())
    try {
        Invoke-WebRequest 'https://downloads.lambdatest.com/hyperexecute/windows/hyperexecute.exe' -OutFile $temp
        Move-Item -Force $temp $cli
    } finally {
        if (Test-Path $temp) { Remove-Item $temp }
    }
}
$config = if ($Verify) { 'hyperexecute-verify.yaml' } else { 'hyperexecute.yaml' }
& $cli --user $env:LT_USERNAME --key $env:LT_ACCESS_KEY --config $config
exit $LASTEXITCODE
