"""Dit si VoiceOver était dans l'état « répétitions » pendant la lecture d'une page : un défaut vu le 11 décembre 2026,
après des redémarrages de l'iPhone simulé (exécutions 48797542545 et 48799400616).

Dans cet état, VoiceOver répète le texte de chaque élément (« NOTRE SOCIÉTÉ NOTRE SOCIÉTÉ ») et perd le niveau des
titres (« En-tête » seul, ou le premier nombre du titre pris pour son niveau). Une page lue dans cet état ne compte pas
comme lue : lire_pages.sh refait l'essai. La cause n'est pas connue : l'état arrive surtout après un redémarrage de
l'iPhone simulé, mais aussi au premier essai (exécution 48800573361).

Règle, essayée sur les 16 lectures du 11 décembre (7 dans cet état, 9 normales, toutes bien reconnues) : l'état est
« répétitions » si au moins
5 phrases répètent leur texte, ou au moins 2 titres sont annoncés sans niveau, ou, sur une page courte (20 phrases au
plus), au moins une phrase répétée et un titre sans niveau.

Usage : python3 -I etat_voiceover.py <fichier>  ; le fichier contient les lignes du relevé (numéro, heure, phrase),
avec ou sans les deux colonnes « BANC-VO » et numéro de page devant. Écrit « normal » ou « répétitions », puis le compte.
"""
import re
import sys

CONTENEUR = re.compile(r', (?:article|navigation|list|banner|Repère|Landmark|liste|Début de la liste|List start)\b')
ROLES = ('Niveau d’en-tête', "Niveau d'en-tête", 'Heading level')


def repetee(u):
    for i in range(3, len(u)):
        if u[i] != ' ':
            continue
        p, reste = u[:i], u[i + 1:]
        if CONTENEUR.search(p):
            continue
        if reste.startswith(p + ' ') or reste == p or (len(u) >= 63 and 8 <= len(reste) < len(p) and p.startswith(reste)):
            return True
    return False


def titre_sans_niveau(u):
    u = u.rstrip()  # « … Heading level » coupé juste après « level »
    if re.search(r'(?:Niveau d[’\']en-tête|Heading level) \d', u):
        return False
    if len(u) >= 63 and any(u.endswith(' ' + r[:k]) for r in ROLES for k in range(2, len(r) + 1)):
        return False  # le niveau est seulement coupé à 64 caractères
    return bool(re.search(r'\b(?:En-tête|Heading)\b', u))


phrases = []
for l in open(sys.argv[1], encoding='utf-8', errors='replace'):
    c = l.rstrip('\n').split('\t')
    if c and c[0] == 'BANC-VO':
        c = c[2:]
    if len(c) >= 3 and c[0].isdigit():
        phrases.append(c[2])
rep = sum(1 for u in phrases if repetee(u))
sans = sum(1 for u in phrases if titre_sans_niveau(u))
mauvais = rep >= 5 or sans >= 2 or (len(phrases) <= 20 and rep >= 1 and sans >= 1)
print('répétitions' if mauvais else 'normal')
print(f'{len(phrases)} phrases, {rep} répétées, {sans} titres sans niveau')
