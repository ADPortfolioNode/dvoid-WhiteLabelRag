# PocketProRoot start for PowerShell (verbose).
# PowerShell cannot run ./start.sh — it silently does nothing, which
# looks like a hung start while an old server keeps answering.
# This wrapper prints every step and hands off to Git Bash.
$ErrorActionPreference = "Stop"
Write-Host "================================================="
Write-Host "PocketProRoot start (PowerShell wrapper, verbose)"
Write-Host "================================================="
Write-Host "  Folder:  $PSScriptRoot"
Write-Host "  Note:    ./start.sh does not run in PowerShell. Using Git Bash for you."
$bash = @(
  "$env:ProgramFiles\Git\bin\bash.exe",
  "${env:ProgramFiles(x86)}\Git\bin\bash.exe",
  "$env:LOCALAPPDATA\Programs\Git\bin\bash.exe"
) | Where-Object { $_ -and (Test-Path $_) } | Select-Object -First 1
if (-not $bash) {
  Write-Host "  FAILED: Git Bash not found. Install Git for Windows, or open Git Bash"
  Write-Host "  in this folder and run:  ./start.sh"
  exit 1
}
Write-Host "  Git Bash: $bash"
Write-Host "  Running: ./start.sh $($args -join ' ')"
Write-Host "  Every step will print below. No output = it did not start."
# Pass folder/args as separate arguments — paths with spaces or
# apostrophes must not break or inject into the bash command.
& $bash -lc 'cd "$1" && shift && ./start.sh "$@"' -- $PSScriptRoot @args
$code = $LASTEXITCODE
if ($code -ne 0) {
  Write-Host "  FAILED: start.sh exited with code $code. Read the last [step] line above."
  exit $code
}
Write-Host "  Done. Open the ready link printed above (hard-refresh Ctrl+F5 if old page shows)."
