"""Dit si VoiceOver était dans l'état « répétitions » pendant la lecture d'une page : un défaut vu le 11 décembre 2026,
après des redémarrages de l'iPhone simulé (exécutions 48797542545 et 48799400616), et aussi sur des premiers essais.

Dans cet état, VoiceOver répète le texte de chaque élément (« NOTRE SOCIÉTÉ NOTRE SOCIÉTÉ ») et perd le niveau des
titres (« En-tête » seul, ou le premier nombre du titre pris pour son niveau). Le journal de VoiceOver le montre dans
sa demande de parole : là où il n'ajoute d'habitude rien après un texte, ou le niveau après un titre, il ajoute le texte
une deuxième fois (exécution 48822990908). L'état peut commencer au milieu d'une lecture. Sa cause n'est pas connue.
Une page lue dans cet état ne compte pas comme lue : lire_pages.sh refait l'essai.

Règle, essayée sur les 16 lectures du 11 décembre (7 dans cet état, 9 normales, toutes bien reconnues) : l'état est
« répétitions » si au moins 5 phrases répètent leur texte, ou au moins 2 titres sont annoncés sans niveau, ou, sur une
page courte (20 phrases au plus), au moins une phrase répétée et un titre sans niveau.

Avec le journal de VoiceOver (version 1.6) : chaque phrase coupée à 64 caractères est remplacée par la phrase entière
de la demande de parole (completer.py), quand elle s'y trouve. Sans lui, une répétition cachée derrière la coupure
échappe à la règle : sur la page d'essai des cookies, une lecture dans cet état a été gardée (exécution 48822990908).

Usage : python3 -I etat_voiceover.py <fichier> [journal_voiceover.ndjson] ; le fichier contient les lignes du relevé
(numéro, heure, phrase), avec ou sans les deux colonnes « BANC-VO » et numéro de page devant. Un relevé complété par
completer.py sert tel quel : la phrase entière notée en quatrième colonne remplace la phrase coupée. Écrit « normal »
ou « répétitions », puis le compte.
"""
import importlib.util
import re
import sys
from pathlib import Path

CONTENEUR = re.compile(r', (?:article|navigation|list|banner|Repère|Landmark|liste|Début de la liste|List start)\b')
ROLES = ('Niveau d’en-tête', "Niveau d'en-tête", 'Heading level')
COUPE = 64


def repetee(u, coupee=True):
    for i in range(3, len(u)):
        if u[i] != ' ':
            continue
        p, reste = u[:i], u[i + 1:]
        if CONTENEUR.search(p):
            continue
        if reste.startswith(p + ' ') or reste == p:
            return True
        # phrase coupée à 64 caractères au milieu de la répétition
        if coupee and len(u) >= 63 and 8 <= len(reste) < len(p) and p.startswith(reste):
            return True
    return False


def titre_sans_niveau(u, coupee=True):
    u = u.rstrip()  # « … Heading level » coupé juste après « level »
    if re.search(r'(?:Niveau d[’\']en-tête|Heading level) \d', u):
        return False
    if coupee and len(u) >= 63 and any(u.endswith(' ' + r[:k]) for r in ROLES for k in range(2, len(r) + 1)):
        return False  # le niveau est seulement coupé à 64 caractères
    return bool(re.search(r'\b(?:En-tête|Heading)\b', u))


ENTIERE = re.compile(r"^\[phrase entière, d'après la demande de parole de VoiceOver : « (.*) »\]$")


def lignes(fichier):
    """(heure, phrase, phrase entière notée par completer.py ou None) pour chaque ligne lue du relevé."""
    for l in open(fichier, encoding='utf-8', errors='replace'):
        c = l.rstrip('\n').split('\t')
        if c and c[0] == 'BANC-VO':
            c = c[2:]
        if len(c) >= 3 and c[0].isdigit():
            m = ENTIERE.match(c[3]) if len(c) >= 4 else None
            yield c[1], c[2], m.group(1) if m else None


def main():
    demandes, completer = [], None
    avec_journal = len(sys.argv) > 2 and Path(sys.argv[2]).exists()
    if avec_journal:
        spec = importlib.util.spec_from_file_location('completer', Path(__file__).with_name('completer.py'))
        completer = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(completer)
        demandes = completer.demandes_de_parole(sys.argv[2])
    phrases = []  # (phrase, peut-être coupée ?) : seule une phrase entière du journal est sûre de ne pas l'être
    coupees = entieres = 0
    for heure, u, notee in lignes(sys.argv[1]):
        if len(u) >= COUPE:
            coupees += 1
            entiere = notee
            if entiere is None and demandes:
                try:
                    entiere = completer.phrase_entiere(completer.heure_releve(heure), u, demandes)
                except ValueError:
                    entiere = None
            if entiere:
                entieres += 1
                phrases.append((entiere, False))
                continue
        phrases.append((u, True))
    rep = sum(1 for u, c in phrases if repetee(u, c))
    sans = sum(1 for u, c in phrases if titre_sans_niveau(u, c))
    mauvais = rep >= 5 or sans >= 2 or (len(phrases) <= 20 and rep >= 1 and sans >= 1)
    print('répétitions' if mauvais else 'normal')
    print(f'{len(phrases)} phrases, {rep} répétées, {sans} titres sans niveau'
          + (f' ; phrases coupées lues en entier dans le journal : {entieres} sur {coupees}' if avec_journal or entieres
             else ''))


if __name__ == '__main__':
    main()
