"""Recolle le texte entier des phrases que le service d'Apple a coupées à 64 caractères.

Le service (XCUIVoiceOverService) rend ce que dit VoiceOver, coupé à 64 caractères. VoiceOver écrit, lui, dans le
journal du système de l'iPhone simulé, le texte entier de chaque élément où il se place (« Will set element: <texte>
{{x, y}, {l, h}} <application> »). Chaque ligne du relevé du banc porte son heure ; le dernier élément choisi par
VoiceOver avant cette heure est l'élément de la ligne.

Le relevé garde les mots de VoiceOver tels quels. Pour une phrase coupée, le texte entier de l'élément est ajouté à la
fin de la ligne, en disant d'où il vient. Ce n'est pas la phrase complète prononcée : le journal ne donne pas les mots
que VoiceOver ajoute (« Bouton », « Lien interne »…).

Usage : python3 -I completer.py <dossier des pièces jointes> <journal_voiceover.ndjson> <dossier de sortie>
Sortie : un fichier par page, NN_voiceover_ios_complet.txt ; sur la sortie standard, une ligne par page.
"""
import json
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

COUPE = 64
CHOIX = re.compile(r'^Will set element: (?:VOTElement 0x[0-9a-f]+ \{ <AXUIElement: 0x[0-9a-f]+> \} )?'
                   r'(.*) \{\{[^{}]*\}, \{[^{}]*\}\} (\S+)\s*$', re.S)
LIGNE = re.compile(r'^(\d+)\t(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d\.\d+)\t(.*)$')
MARGE = timedelta(milliseconds=50)


def heure_journal(texte):
    """« 2026-12-11 11:17:18.639123+0000 » (journal) : heure en temps universel."""
    return datetime.strptime(texte, '%Y-%m-%d %H:%M:%S.%f%z').astimezone(timezone.utc)


def heure_releve(texte):
    """« 2026-12-11 11:17:18.639 » (relevé du banc, déjà en temps universel)."""
    return datetime.strptime(texte, '%Y-%m-%d %H:%M:%S.%f').replace(tzinfo=timezone.utc)


def choix_de_voiceover(journal):
    """Les éléments choisis par VoiceOver, dans l'ordre : (heure, texte, application)."""
    choix = []
    for l in Path(journal).read_text(encoding='utf-8', errors='replace').splitlines():
        try:
            e = json.loads(l)
        except ValueError:
            continue
        m = CHOIX.match(e.get('eventMessage') or '')
        if m and e.get('timestamp'):
            choix.append((heure_journal(e['timestamp']), m.group(1), m.group(2)))
    return sorted(choix, key=lambda c: c[0])


def completer(lignes, choix):
    """Ajoute le texte entier aux phrases coupées. Rend les lignes et le nombre de phrases complétées."""
    sortie, faites, avant = [], 0, None
    for l in lignes:
        m = LIGNE.match(l)
        if not m:
            sortie.append(l)
            continue
        t, dit = heure_releve(m.group(2)), m.group(3)
        if len(dit) >= COUPE and not dit.startswith('['):
            candidats = [c for c in choix if c[0] <= t + MARGE and (avant is None or c[0] > avant - MARGE)]
            if candidats:
                texte = candidats[-1][1]
                debut = texte[:20]
                accord = '' if debut and debut in dit else ' (à vérifier : ce texte ne commence pas comme la phrase)'
                l += f'\t[texte entier de l\'élément, d\'après le journal de VoiceOver : « {texte} »{accord}]'
                faites += 1
            else:
                l += '\t[coupée à 64 caractères ; rien dans le journal de VoiceOver à cette heure-là]'
        avant = t
        sortie.append(l)
    return sortie, faites


def releves(pieces):
    """Les relevés de VoiceOver dans les pièces jointes exportées (manifest.json de xcresulttool)."""
    pieces = Path(pieces)
    trouves = []
    for test in json.loads((pieces / 'manifest.json').read_text(encoding='utf-8')):
        for a in test.get('attachments', []):
            nom = a.get('suggestedHumanReadableName', '')
            m = re.match(r'(\d\d)_voiceover_ios', nom)
            if m and (pieces / a['exportedFileName']).exists():
                trouves.append((m.group(1), pieces / a['exportedFileName']))
    return sorted(trouves)


def main():
    pieces, journal, dossier = sys.argv[1], sys.argv[2], Path(sys.argv[3])
    dossier.mkdir(parents=True, exist_ok=True)
    choix = choix_de_voiceover(journal) if Path(journal).exists() else []
    print(f'journal de VoiceOver : {len(choix)} éléments choisis')
    for numero, f in releves(pieces):
        lignes, faites = completer(f.read_text(encoding='utf-8').splitlines(), choix)
        (dossier / f'{numero}_voiceover_ios_complet.txt').write_text('\n'.join(lignes) + '\n', encoding='utf-8')
        coupees = sum(1 for l in lignes if '\t[coupée' in l or '\t[texte entier' in l)
        print(f'page {numero} : {coupees} phrase(s) coupée(s), {faites} complétée(s) par le journal de VoiceOver')


if __name__ == '__main__':
    main()
