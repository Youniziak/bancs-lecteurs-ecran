# Construit la voix du banc (voix_banc.dll) pour une architecture, dans un environnement de Visual Studio déjà prêt
# (cl dans le PATH : action ilammy/msvc-dev-cmd, avec arch: x64 puis arch: x86).
# Usage : construire_voix.ps1 -Arch x64     (ou x86)
# Sortie attendue : « voix construite : …\x64\voix_banc.dll », puis son empreinte.
param([Parameter(Mandatory = $true)][ValidateSet('x64', 'x86')][string]$Arch)
$ErrorActionPreference = 'Stop'
$sortie = Join-Path $env:RUNNER_TEMP "voix\$Arch"
New-Item -ItemType Directory -Force $sortie | Out-Null
$cpp = Join-Path $PSScriptRoot 'voix_banc.cpp'
$def = Join-Path $PSScriptRoot 'voix_banc.def'
Push-Location $sortie
try {
  cl /nologo /O2 /EHsc /MT /LD /utf-8 /W3 $cpp /Fe:voix_banc.dll /link "/DEF:$def" ole32.lib
  if ($LASTEXITCODE -ne 0) { throw "construction de la voix ($Arch) : code $LASTEXITCODE" }
} finally {
  Pop-Location
}
$dll = Join-Path $sortie 'voix_banc.dll'
Write-Host "voix construite : $dll"
Get-FileHash $dll | Format-Table -AutoSize Hash | Out-String | Write-Host
