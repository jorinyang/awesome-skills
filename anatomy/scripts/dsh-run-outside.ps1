<#
  Run one command outside the DSH process tree, because Chromium cannot start a
  renderer inside it (see references/dsh.md, section 6).

  A one-shot scheduled task runs the command in a session of its own, then this
  script prints the command's own output and removes the task.

  pwsh -File scripts/dsh-run-outside.ps1 -Command 'node scripts/capture.mjs page.html --out shots/page.png --theme dark'
#>
param(
  [Parameter(Mandatory = $true)][string]$Command,
  [string]$WorkDir = (Get-Location).Path,
  [int]$TimeoutSeconds = 240,
  [string]$TaskName = 'DSH-Anatomy-OneShot'
)

$ErrorActionPreference = 'Stop'
$stamp = [guid]::NewGuid().ToString('N').Substring(0, 8)
$dir = Join-Path $env:TEMP "anatomy-oneshot-$stamp"
New-Item -ItemType Directory -Force -Path $dir | Out-Null
$cmd = Join-Path $dir 'run.cmd'
$log = Join-Path $dir 'out.log'

$lines = @(
  '@echo off',
  ('cd /d "' + $WorkDir + '"'),
  ('call ' + $Command + ' > "' + $log + '" 2>&1'),
  ('>>"' + $log + '" echo EXIT=%ERRORLEVEL%')
)
Set-Content -Path $cmd -Value ($lines -join "`r`n") -Encoding ASCII

schtasks /Create /TN $TaskName /TR ('"' + $cmd + '"') /SC ONCE /ST 23:59 /F | Out-Null
schtasks /Run /TN $TaskName | Out-Null

$deadline = (Get-Date).AddSeconds($TimeoutSeconds)
$done = $false
while ((Get-Date) -lt $deadline) {
  Start-Sleep -Milliseconds 700
  if (Test-Path $log) {
    $text = Get-Content $log -Raw -ErrorAction SilentlyContinue
    if ($text -match 'EXIT=(\d+)') { $done = $true; break }
  }
}

schtasks /Delete /TN $TaskName /F | Out-Null
if (-not $done) {
  Write-Output "timed out after $TimeoutSeconds s; log so far:"
}

$output = if (Test-Path $log) { Get-Content $log -Raw } else { '(no output)' }
$code = 1
if ($output -match 'EXIT=(\d+)') { $code = [int]$Matches[1] }
$output = $output -replace 'EXIT=\d+\s*$', ''
Write-Output $output.TrimEnd()
Remove-Item $dir -Recurse -Force -ErrorAction SilentlyContinue
exit $code