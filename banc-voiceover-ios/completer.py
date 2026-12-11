"""Recolle la phrase entière quand le service d'Apple l'a coupée à 64 caractères.

Le service (XCUIVoiceOverService) rend ce que dit VoiceOver, coupé à 64 caractères. VoiceOver écrit, lui, dans le
journal du système de l'iPhone simulé :
- sa demande de parole, avant de parler (catégorie VOTCommon, « SEND req … OutputRequest ») : un « Action: '…' » par
  morceau de la phrase, le texte de l'élément puis ce que VoiceOver y ajoute (rôle, niveau, état). Mis bout à bout avec
  une espace, les morceaux non vides font la phrase entière. Vérifié le 11 décembre 2026 (exécution 48822990908) : les
  51 phrases relevées sur les pages d'essai y sont toutes, entre 2,4 secondes avant et l'heure de leur relevé ; la
  demande de l'élément suivant arrive juste après cette heure ;
- le texte entier de chaque élément où il se place (« Will set element: <texte> {{x, y}, {l, h}} <application> »),
  sans les mots qu'il ajoute (« Bouton », « Lien interne »…). Ne sert que si la demande de parole manque.

Le relevé garde les mots de VoiceOver tels quels. Pour une phrase coupée, la phrase entière (ou, à défaut, le texte
entier de l'élément) est ajoutée à la fin de la ligne, en disant d'où elle vient.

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
MORCEAU = re.compile(r"Action: '(.*?)'(?=\n|$)", re.S)
AVANT = timedelta(seconds=3)  # la demande de parole d'une ligne arrive au plus 3 secondes avant son relevé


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


def demandes_de_parole(journal):
    """Les demandes de parole de VoiceOver, dans l'ordre : (heure, phrase entière)."""
    demandes = []
    for l in Path(journal).read_text(encoding='utf-8', errors='replace').splitlines():
        if 'OutputRequest' not in l:
            continue
        try:
            e = json.loads(l)
        except ValueError:
            continue
        m = e.get('eventMessage') or ''
        if 'SEND' in m and 'OutputRequest' in m and e.get('timestamp'):
            morceaux = [a for a in MORCEAU.findall(m) if a.strip()]
            if morceaux:
                demandes.append((heure_journal(e['timestamp']), ' '.join(morceaux)))
    return sorted(demandes, key=lambda d: d[0])


def espaces(texte):
    return re.sub(r'\s+', ' ', texte).strip()


def phrase_entiere(t, dit, demandes):
    """La dernière demande de parole faite avant l'heure t du relevé (3 secondes au plus) qui commence par la phrase
    coupée. Jamais une demande faite après t : ce serait celle de l'élément suivant."""
    debut = espaces(dit)
    trouvees = [d for d in demandes if t - AVANT <= d[0] <= t and espaces(d[1]).startswith(debut)]
    return trouvees[-1][1] if trouvees else None


def completer(lignes, choix, demandes=()):
    """Ajoute la phrase entière (ou le texte entier de l'élément) aux phrases coupées. Rend les lignes et le nombre de
    phrases complétées."""
    sortie, faites, avant = [], 0, None
    for l in lignes:
        m = LIGNE.match(l)
        if not m:
            sortie.append(l)
            continue
        t, dit = heure_releve(m.group(2)), m.group(3)
        # une phrase qui commence par un crochet peut être dite par VoiceOver (« [INFOGRAPHIC], article … ») ; seules les
        # erreurs du banc (« [erreur du banc … ] ») ne sont pas des phrases
        if len(dit) >= COUPE and not dit.startswith('[erreur du banc'):
            entiere = phrase_entiere(t, dit, demandes) if demandes else None
            candidats = [c for c in choix if c[0] <= t + MARGE and (avant is None or c[0] > avant - MARGE)]
            if entiere:
                l += f'\t[phrase entière, d\'après la demande de parole de VoiceOver : « {entiere} »]'
                faites += 1
            elif candidats:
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
    demandes = demandes_de_parole(journal) if Path(journal).exists() else []
    print(f'journal de VoiceOver : {len(choix)} éléments choisis, {len(demandes)} demandes de parole')
    for numero, f in releves(pieces):
        lignes, faites = completer(f.read_text(encoding='utf-8').splitlines(), choix, demandes)
        (dossier / f'{numero}_voiceover_ios_complet.txt').write_text('\n'.join(lignes) + '\n', encoding='utf-8')
        coupees = sum(1 for l in lignes if '\t[coupée' in l or '\t[texte entier' in l or '\t[phrase entière' in l)
        entieres = sum(1 for l in lignes if '\t[phrase entière' in l)
        print(f'page {numero} : {coupees} phrase(s) coupée(s), {faites} complétée(s) par le journal de VoiceOver, '
              f'dont {entieres} en entier (demande de parole)')


if __name__ == '__main__':
    main()
