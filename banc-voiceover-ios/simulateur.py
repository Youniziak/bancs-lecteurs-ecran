"""Choisit, pour le simulateur du banc, le dernier iOS installé et un iPhone de base (« iPhone 17 », par exemple).

Usage : python3 simulateur.py
Sortie attendue : une ligne « <runtime> <type d'appareil> <version d'iOS> <nom de l'iPhone> », par exemple
com.apple.CoreSimulator.SimRuntime.iOS-27-0 com.apple.CoreSimulator.SimDeviceType.iPhone-17 27.0 iPhone 17
"""
import json
import re
import subprocess

sortie = subprocess.run(['xcrun', 'simctl', 'list', 'runtimes', '-j'], capture_output=True, text=True, check=True).stdout
# Les iOS ordinaires seulement : l'image Xcode 27 a aussi un iOS réservé à un appareil (« iOS-27-2-iPhone19-4 », pour
# l'« iPhone Duo », pliable), pris par erreur au premier essai.
runtimes = [r for r in json.loads(sortie)['runtimes'] if r.get('platform') == 'iOS' and r.get('isAvailable')
            and re.fullmatch(r'com\.apple\.CoreSimulator\.SimRuntime\.iOS-\d+-\d+', r['identifier'])]
runtimes.sort(key=lambda r: [int(p) for p in r['version'].split('.')])
rt = runtimes[-1]
types = rt.get('supportedDeviceTypes', [])
base = [t for t in types if re.fullmatch(r'iPhone \d+', t['name'])] or [t for t in types if t['name'].startswith('iPhone')]
base.sort(key=lambda t: int(m.group()) if (m := re.search(r'\d+', t['name'])) else 0)
print(rt['identifier'], base[-1]['identifier'], rt['version'], base[-1]['name'])
