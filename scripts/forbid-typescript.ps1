$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$Forbidden = Get-ChildItem -Path "$Root\frontend\src" -Recurse -Include *.ts,*.tsx -File -ErrorAction SilentlyContinue
if ($Forbidden) {
  Write-Error "TypeScript files are not allowed under frontend/src: $($Forbidden.FullName -join ', ')"
}
Write-Host "OK: no TypeScript under frontend/src"
