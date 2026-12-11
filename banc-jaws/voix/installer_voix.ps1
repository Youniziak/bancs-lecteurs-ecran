# Inscrit la voix du banc JAWS dans Windows (voix_banc.dll, construite avant par construire_voix.ps1 en 64 et 32 bits).
# C'est une voix SAPI 5 qui ne fait aucun son : chaque texte qu'un lecteur d'écran lui donne à dire part vers le canal
# nommé \\.\pipe\my_pipe, où l'attend serveur_voix.js. JAWS n'est pas modifié : il parle avec la synthèse « Microsoft
# Speech API version 5 », comme avec n'importe quelle voix de Windows.
#
# Machine jetable seulement (les machines de GitHub) : la voix du banc devient la seule voix SAPI 5 de la machine (les
# autres sont retirées du registre, après avoir été notées), pour que JAWS ne puisse pas en prendre une autre.
# Le registre est écrit avec reg.exe et ses options /reg:64 et /reg:32 (programmes 64 et 32 bits). Au deuxième essai
# du banc, Remove-Item de PowerShell s'arrêtait sur une clé de voix de la vue 32 bits.
# À lancer en administrateur (les machines de GitHub le sont).
# Sortie attendue : la liste des voix retirées, puis « voix du banc installée ».
$ErrorActionPreference = 'Stop'
$construites = Join-Path $env:RUNNER_TEMP 'voix'
$sortie = Join-Path $PSScriptRoot '..\sortie'
New-Item -ItemType Directory -Force $sortie | Out-Null
$clsid = '{6E5D1B8A-3C2F-4A9B-9F21-7B0C5E4D2A91}'
$nom = 'Voix du banc'
$dest = 'C:\Program Files\Voix du banc'

function Ajoute([string]$cle, [string]$valeur, [string]$vue, [string]$nomValeur = '') {
  if ($nomValeur) { $r = & reg.exe add $cle /v $nomValeur /d $valeur /f "/reg:$vue" }
  else { $r = & reg.exe add $cle /ve /d $valeur /f "/reg:$vue" }
  if ($LASTEXITCODE -ne 0) { throw "reg add $cle ($nomValeur, vue $vue bits) : code $LASTEXITCODE" }
}

New-Item -ItemType Directory -Force "$dest\x64", "$dest\x86" | Out-Null
Copy-Item -Force (Join-Path $construites 'x64\voix_banc.dll') "$dest\x64\"
Copy-Item -Force (Join-Path $construites 'x86\voix_banc.dll') "$dest\x86\"

# Les voix déjà là (jetons et énumérateurs de jetons), dans les deux vues : notées, puis retirées
$retirees = @()
foreach ($vue in '64', '32') {
  foreach ($cat in 'Tokens', 'TokenEnums') {
    $base = "HKLM\SOFTWARE\Microsoft\Speech\Voices\$cat"
    $prefixe = "HKEY_LOCAL_MACHINE\SOFTWARE\Microsoft\Speech\Voices\$cat\"
    $cles = & reg.exe query $base "/reg:$vue" 2>$null | Where-Object { $_.StartsWith($prefixe) }
    foreach ($cle in $cles) {
      if ($cle.EndsWith('\VoixDuBanc')) { continue }
      $null = & reg.exe delete $cle /f "/reg:$vue" 2>&1
      $etat = if ($LASTEXITCODE -eq 0) { 'retirée' } else { "NON retirée (code $LASTEXITCODE)" }
      $retirees += "vue $vue bits : $cle : $etat"
    }
  }
}
$global:LASTEXITCODE = 0
$retirees | Set-Content -Encoding utf8 (Join-Path $sortie 'voix_retirees.txt')
$retirees | ForEach-Object { Write-Host "  $_" }

foreach ($v in @(@('64', "$dest\x64\voix_banc.dll"), @('32', "$dest\x86\voix_banc.dll"))) {
  $vue = $v[0]
  # L'objet COM de la voix
  $com = "HKLM\SOFTWARE\Classes\CLSID\$clsid"
  Ajoute $com $nom $vue
  Ajoute "$com\InprocServer32" $v[1] $vue
  Ajoute "$com\InprocServer32" 'Both' $vue 'ThreadingModel'
  # Le jeton de la voix. Langues : 409 (anglais, États-Unis) et 40C (français), pour que JAWS garde cette voix sur une
  # page en français.
  $jeton = 'HKLM\SOFTWARE\Microsoft\Speech\Voices\Tokens\VoixDuBanc'
  Ajoute $jeton $nom $vue
  Ajoute $jeton $clsid $vue 'CLSID'
  Ajoute $jeton $nom $vue '409'
  $attributs = [ordered]@{ Age = 'Adult'; Gender = 'Male'; Language = '409;40C'; Name = $nom; Vendor = 'Banc' }
  foreach ($a in $attributs.GetEnumerator()) { Ajoute "$jeton\Attributes" $a.Value $vue $a.Key }
}

# La voix du banc devient la voix par défaut de l'utilisateur
Ajoute 'HKCU\SOFTWARE\Microsoft\Speech\Voices' 'HKEY_LOCAL_MACHINE\SOFTWARE\Microsoft\Speech\Voices\Tokens\VoixDuBanc' '64' 'DefaultTokenId'
& reg.exe query 'HKLM\SOFTWARE\Microsoft\Speech\Voices\Tokens' /s '/reg:64' | Write-Host
Write-Host 'voix du banc installée'
