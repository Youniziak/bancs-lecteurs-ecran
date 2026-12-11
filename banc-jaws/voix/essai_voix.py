"""Essai de la voix du banc, avant JAWS : un texte posé exprès, dit par Windows avec la voix du banc, doit arriver dans
le fichier du serveur de la voix. En 64 bits (Python) et en 32 bits (PowerShell 32 bits), parce qu'on ne sait pas
encore lequel des deux JAWS charge.

Usage : python -I banc-jaws/voix/essai_voix.py
Sortie attendue : deux lignes « 64 bits : reçu » et « 32 bits : reçu », puis « voix du banc : essai réussi ».
"""
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ICI = Path(__file__).resolve().parent
SORTIE = ICI.parent / 'sortie'
SORTIE.mkdir(exist_ok=True)
FICHIER = SORTIE / 'essai_voix.jsonl'
FICHIER.unlink(missing_ok=True)

serveur = subprocess.Popen(['node', str(ICI / 'serveur_voix.js'), str(FICHIER)])
try:
    time.sleep(2)
    import win32com.client
    voix = win32com.client.Dispatch('SAPI.SpVoice')
    jetons = voix.GetVoices()
    print('voix SAPI 5 vues en 64 bits :', [jetons.Item(i).GetDescription() for i in range(jetons.Count)])
    print('voix par défaut :', voix.Voice.GetDescription())
    try:
        voix.Speak('Essai de la voix du banc, en 64 bits.')
    except Exception as e:  # noqa: BLE001 - on veut voir l'erreur dans le journal de GitHub
        print('64 bits : erreur de SAPI :', e)
    ps32 = os.path.expandvars(r'%windir%\SysWOW64\WindowsPowerShell\v1.0\powershell.exe')
    r = subprocess.run([ps32, '-NoProfile', '-Command',
                        "$v = New-Object -ComObject SAPI.SpVoice; "
                        "'voix SAPI 5 vues en 32 bits : ' + (($v.GetVoices() | ForEach-Object { $_.GetDescription() }) -join ', '); "
                        "$v.Speak('Essai de la voix du banc, en 32 bits.') | Out-Null"],
                       capture_output=True, text=True, timeout=60)
    print(r.stdout.strip(), r.stderr.strip())
    time.sleep(2)
finally:
    serveur.terminate()

recu = [json.loads(l) for l in FICHIER.read_text(encoding='utf-8').splitlines() if l.strip()] if FICHIER.exists() else []
print('messages reçus :', recu)
ok = {b: any(m['type'] == 'speech' and f'en {b} bits' in m['texte'] for m in recu) for b in ('64', '32')}
for b, v in ok.items():
    print(f'{b} bits : {"reçu" if v else "RIEN REÇU"}')
if ok['64'] or ok['32']:
    print('voix du banc : essai réussi')
    sys.exit(0)
print('voix du banc : essai raté, rien de ce texte posé exprès n\'est arrivé')
sys.exit(1)
