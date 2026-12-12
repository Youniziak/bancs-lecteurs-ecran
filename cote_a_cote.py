"""Met côte à côte ce que disent les lecteurs d'écran des bancs, page par page.

Usage : python3 -I cote_a_cote.py <dossier des résultats déchiffrés> > rapport.md
Le dossier : ce que recuperer.sh a déchiffré (un dossier par artefact), ou tout dossier qui contient des relevés des
bancs (fichiers .txt qui commencent par « === <lecteur> : <adresse> : … === », ou « === page … » pour TalkBack).
Réponse attendue : le rapport, en Markdown ; sur la sortie d'erreur, une ligne par lecteur trouvé, avec son nombre de
pages.

Pour chaque page : les titres, rapprochés d'un lecteur à l'autre, avec les différences (niveau, titre absent d'un
relevé, titre coupé en plusieurs arrêts) et les sauts de niveau ; puis, lecteur par lecteur, ses mots : titres, premiers
appuis sur Tab, éléments dits sans nom (le lecteur ne dit que le rôle), images, champs et cadres. Le rapprochement compare
les textes sans ponctuation, sans accents et sans les mots des lecteurs (« heading », « link », « colon »…) : c'est une
piste, à vérifier dans les mots des lecteurs, cités tels quels.
VoiceOver sur iPhone : le relevé coupe les phrases à 64 caractères ; la phrase entière, quand le banc l'a retrouvée dans
le journal de VoiceOver (dossier complet/), est utilisée et marquée.
"""
import datetime
import difflib
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path
from urllib.parse import urlparse

LECTEURS = {'jaws': 'JAWS', 'nvda': 'NVDA', 'voiceover': 'VoiceOver sur Mac', 'talkback': 'TalkBack',
            'voiceover-ios': 'VoiceOver sur iPhone'}
# ordre du rapprochement des titres : d'abord ceux qui ont une liste des titres (touche H), puis les lectures
ORDRE = ['jaws', 'nvda', 'voiceover', 'talkback', 'voiceover-ios']
# texte affiché pour un titre : celui du lecteur qui dit le moins de mots à lui
AFFICHAGE = ['nvda', 'voiceover', 'talkback', 'jaws', 'voiceover-ios']
ENTETE = re.compile(r'^=== (jaws|nvda|voiceover-ios|voiceover) : (\S+) : (.*?) ===\s*$')
ENTETE_TALKBACK = re.compile(r'^=== page (\S+) : (\S+) ===\s*$')
ENTIERE = re.compile(r"\t\[(?:phrase entière, d'après la demande de parole|texte entier de l'élément, d'après le journal)"
                     r" de VoiceOver : « (.*) »( \(à vérifier[^)]*\))?\]$")
COUPEE = re.compile(r'\t\[coupée à 64 caractères[^\]]*\]$')
NUMERO = re.compile(r'^\d+\t')
HEURE = re.compile(r'^\d{4}-\d\d-\d\d [\d:.]+\t')
MOTIFS = re.compile(r'graphic|\bimage\b|frame|cadre|\bedit\b|champ de texte|combo box|check box|case à cocher|'
                    r'radio button|bouton radio|lightbox|\btable\b|tableau|unlabeled', re.I)
TITRE = {  # pour chaque lecteur, les façons d'annoncer un titre, à essayer dans l'ordre
    'jaws': [re.compile(r'^heading level (?P<n>\d)\s+(?P<t>.+)$'), re.compile(r'^(?P<t>.*?)\s*heading level (?P<n>\d)\b')],
    'nvda': [re.compile(r'^heading,\s*level (?P<n>\d),\s*(?P<t>.+)$'),
             re.compile(r'^(?P<t>.*?)\s*heading,\s*level (?P<n>\d)\b')],
    'voiceover': [re.compile(r'^heading level (?P<n>\d)\s*(?P<t>.*?)(?:\s+(?P<items>\d+) items?)?$')],
    'talkback': [re.compile(r'^(?P<t>.*?)[,\s]+heading (?P<n>\d)$')],
    'voiceover-ios': [re.compile(r'^(?P<t>.*?)\s*(?:Niveau d[’\']en-tête|[Hh]eading level) (?P<n>\d)$')],
}
PREFIXES_NVDA = re.compile(r'^(?:(?:[\w ]+ landmark|region|out of [\w ]+|list,? with \d+ items?|clickable),\s*)+')
# mots que les lecteurs ajoutent au texte : la ponctuation que JAWS dit en mots (« colon », « dash »), les rôles
MOTS_DITS = re.compile(r'\b(?:colon|semicolon|dash|hyphen|left paren|right paren|left bracket|right bracket|'
                       r'vertical bar|slash|bullet|underline|left double angle bracket|right double angle bracket|'
                       r'same page link|visited link|link|clickable|property page|lien interne|lien|french|english)\b')


# ce qu'un lecteur dit d'un élément en plus de son nom : rôle, état, consigne ; une phrase faite seulement de ces mots
# est un élément sans nom (bouton-icône, image sans texte de remplacement…)
ROLES_SEULS = re.compile(r"\b(?:same page|visited|clickable|(?:menu )?pop[- ]up button|link|lien interne|lien|button|"
                         r"french|english|"
                         r"bouton|graphic|image|"
                         r"unlabell?ed(?: \d+)?|collapsed|expanded|edit|double[- ]tap to activate(?: the picker)?|"
                         r"to activate press enter)\b", re.I)


# ce que les lecteurs disent d'un élément sans nom : NVDA et JAWS « Unlabeled », TalkBack « This image isn't labeled »
SANS_ETIQUETTE = re.compile(r"\bunlabell?ed\b|isn[’‘']t labell?ed|not labell?ed", re.I)


def sans_nom(texte):
    """Vrai si le lecteur dit que l'élément n'a pas de nom (« Unlabeled graphic », « This image isn't labeled »), ou s'il
    ne dit que des mots de rôle (« button », « Bouton », « Unlabeled 2 Button | French »)."""
    if SANS_ETIQUETTE.search(texte):
        return True
    reste = ROLES_SEULS.sub(' ', texte)
    return bool(texte.strip()) and not any(c.isalnum() for c in reste)


def cle(texte):
    """Le texte réduit à ses lettres et chiffres, sans accents ni mots des lecteurs : pour rapprocher les titres."""
    t = MOTS_DITS.sub(' ', texte.lower())
    t = unicodedata.normalize('NFKD', t)
    return ''.join(c for c in t if c.isalnum() and not unicodedata.combining(c))


def cle_page(adresse):
    """Une page d'essai servie par un banc (sur la machine, ou un fichier) : son nom ; sinon son adresse."""
    u = urlparse(adresse)
    if u.scheme == 'file' or (u.hostname or '') in ('127.0.0.1', 'localhost', '10.0.2.2'):
        return Path(u.path).name + " (page d'essai)"
    return adresse.rstrip('/') or adresse


def mode_de(texte):
    t = texte.lower()
    if 'titre' in t or 'touche h' in t:
        return 'titres'
    if 'touche tab' in t:
        return 'tabulation'
    if 'chargement' in t:
        return 'chargement'
    return 'parcours'


def numero_page(chemin):
    """Le rang de la page dans la liste, d'après le nom du dossier (06_page, Test_06_5) ; 999 sinon."""
    for p in [chemin.parent.name, chemin.name]:
        m = re.match(r'^(?:Test_)?(\d{2,3})_', p)
        if m:
            return int(m.group(1))
    return 999


def lire_lignes(chemin, lecteur):
    """Les phrases d'un relevé : (texte, note). Sans les marques du banc ni les conseils de TalkBack."""
    sortie, gestes = [], 0
    for brute in chemin.read_text(encoding='utf-8', errors='replace').splitlines()[1:]:
        if brute.startswith('=== geste'):
            gestes += 1
        if not brute.strip() or brute.startswith('==='):
            continue
        l, note = brute, ''
        if NUMERO.match(l):
            l = NUMERO.sub('', l, count=1)
            if lecteur == 'voiceover-ios':
                l = HEURE.sub('', l, count=1)
        elif sortie and lecteur != 'talkback':  # suite d'une phrase sur deux lignes
            texte, n = sortie[-1]
            sortie[-1] = (texte + ' ' + l.strip(), n)
            continue
        m = ENTIERE.search(l)
        if m:
            dit = l[:m.start()]
            l = m.group(1)
            if l != dit:
                note = 'phrase entière, journal de VoiceOver' + (' ; à vérifier' if m.group(2) else '')
        elif COUPEE.search(l):
            l, note = COUPEE.sub('', l), 'coupée à 64 caractères'
        if lecteur == 'talkback' and l.startswith('Double-tap'):
            continue
        if lecteur == 'talkback' and l.startswith('No next'):
            if gestes > 3:
                break  # bout de la page ; ensuite TalkBack passe à la barre de Chrome et repart en haut de la page
            continue  # dans les 3 premiers gestes : TalkBack partait du bas de la page, comme le banc (piloter.sh)
        sortie.append((l.replace('\t', ' ').strip(), note))
    return sortie


def charger(racine):
    """{page: {'adresses': {adresse: {lecteurs}}, 'rang': n, 'lecteurs': {lecteur: {mode: [(texte, note)]}}}}"""
    pages, vus, brutes = {}, {}, 0
    fichiers = sorted(Path(racine).rglob('*.txt'))
    complets = [f for f in fichiers if 'complet' in f.parts]
    for f in fichiers:
        try:
            with f.open(encoding='utf-8', errors='replace') as h:
                premiere = h.readline().rstrip('\n')
        except OSError:
            continue
        m, mt = ENTETE.match(premiere), ENTETE_TALKBACK.match(premiere)
        if m:
            lecteur, adresse, mode = m.group(1), m.group(2), mode_de(m.group(3))
        elif mt:
            lecteur, adresse, mode = 'talkback', mt.group(2), 'parcours'
        else:
            continue
        if lecteur == 'voiceover-ios':
            if complets and 'complet' not in f.parts:
                continue  # relevé brut, coupé à 64 caractères : la version complétée est dans complet/
            if f.name.startswith('00_'):
                continue  # réveil de VoiceOver, avant la première page
            retenus = f.parents[2] / 'retenus.txt' if len(f.parents) > 2 else None
            if retenus and retenus.exists():
                garde = {tuple(l.split('\t')[:2]) for l in retenus.read_text(encoding='utf-8').splitlines() if l.strip()}
                m2 = re.match(r'^Test_(\d+)_(\d+)$', f.parent.name)
                if m2 and (m2.group(1), m2.group(2)) not in garde:
                    continue  # essai pas retenu (refait)
        cle_p = cle_page(adresse)
        if (cle_p, lecteur, mode) in vus:
            continue
        vus[(cle_p, lecteur, mode)] = f
        p = pages.setdefault(cle_p, {'adresses': {}, 'rang': 999, 'lecteurs': {}})
        p['adresses'].setdefault(adresse, set()).add(lecteur)
        p['rang'] = min(p['rang'], numero_page(f))
        p['lecteurs'].setdefault(lecteur, {})[mode] = lire_lignes(f, lecteur)
        if lecteur == 'voiceover-ios':
            # un relevé complété a un crochet pour toute phrase de 64 caractères ou plus : sans crochet, relevé brut
            for l in f.read_text(encoding='utf-8', errors='replace').splitlines()[1:]:
                c = HEURE.sub('', NUMERO.sub('', l, count=1), count=1).split('\t')
                if NUMERO.match(l) and len(c) == 1 and len(c[0]) >= 64 and not c[0].startswith('[erreur du banc'):
                    brutes += 1
    # pages que VoiceOver sur iPhone n'a pas lues : « aucun » essai retenu dans retenus.txt (numéro, essai, adresse)
    for r in sorted(Path(racine).rglob('retenus.txt')):
        for l in r.read_text(encoding='utf-8', errors='replace').splitlines():
            c = l.split('\t')
            if len(c) < 3 or c[1] != 'aucun':
                continue
            essais = len({d.name for d in r.parent.glob(f'*/Test_{c[0]}_*') if d.is_dir()})
            p = pages.setdefault(cle_page(c[2]), {'adresses': {}, 'rang': 999, 'lecteurs': {}})
            p['rang'] = min(p['rang'], int(c[0]) if c[0].isdigit() else 999)
            p.setdefault('demandees', set()).add(c[2])
            p.setdefault('pas_lue', {})['voiceover-ios'] = (
                'aucun essai retenu' + (f' sur {essais}' if essais else '') + ' : la page a été refaite, sans succès')
    if brutes:
        print(f'attention : {brutes} phrase(s) de VoiceOver sur iPhone de 64 caractères ou plus sans phrase entière'
              ' (relevé brut, sans le dossier complet/ ?) : elles peuvent être coupées', file=sys.stderr)
    return pages


def analyser_titre(lecteur, texte):
    """Le motif qui reconnaît un titre dans la phrase, ou None. NVDA dit le texte avant le rôle dans sa liste des titres
    (« Texte, heading, level 3 »), et le rôle avant pendant la lecture (« heading, level 1, Texte »)."""
    if lecteur == 'nvda':
        texte = PREFIXES_NVDA.sub('', texte)
    for motif in TITRE[lecteur]:
        m = motif.search(texte)
        if m:
            return m
    return None


def titres_du_lecteur(lecteur, modes):
    """[(niveau, texte, note)] : la liste des titres (touche H) si le banc l'a faite, sinon les titres de la lecture.
    La touche H part de l'endroit où est le curseur : quand la page commence par son titre, elle ne le donne pas. Le
    premier titre de la lecture est alors ajouté en tête, avec une note."""
    sortie = titres_de(lecteur, modes.get('titres') or modes.get('parcours') or [], not modes.get('titres'))
    if modes.get('titres') and modes.get('parcours'):
        lus = titres_de(lecteur, modes['parcours'], True)
        # pas un morceau d'un titre connu : la lecture ligne par ligne coupe aussi les titres faits de plusieurs morceaux
        k = cle(lus[0][1]) if lus else ''
        if k and not any(k in c or c in k for c in (cle(t) for _, t, _ in sortie) if c):
            n, t, note = lus[0]
            sortie.insert(0, (n, t, '; '.join(x for x in [note, 'entendu à la lecture, pas à la touche H'] if x)))
    return sortie


def titres_de(lecteur, source, de_la_lecture):
    sortie, precedent = [], None
    for rang, (texte, note) in enumerate(source):
        if lecteur == 'jaws' and 'wrapping to top' in texte.lower():
            break  # JAWS repart du premier titre
        m = analyser_titre(lecteur, texte)
        if not m:
            continue
        t = m.group('t').strip()
        if lecteur == 'nvda':
            t = re.sub(r'[,\s]+$', '', t)
        titre = (int(m.group('n')), t)
        # pendant la lecture, TalkBack redit parfois le même titre deux fois de suite (focus) : un seul titre
        if de_la_lecture and precedent and precedent[0] == titre and precedent[1] == rang - 1:
            precedent = (titre, rang)
            continue
        precedent = (titre, rang)
        n = []
        if note:
            n.append(note)
        if 'items' in m.groupdict() and m.group('items'):
            n.append(f'{m.group("items")} items')
        sortie.append((titre[0], t, ' ; '.join(n)))
    if de_la_lecture:
        # la lecture peut repartir en haut de la page et la relire (TalkBack, sur une page courte) : on s'arrête au retour
        # des deux premiers titres (du premier s'il n'y en a qu'un)
        tete = [x[:2] for x in sortie[:2]]
        for k in range(1, len(sortie)):
            if [x[:2] for x in sortie[k:k + len(tete)]] == tete or (len(tete) > 1 and k == len(sortie) - 1
                                                                      and sortie[k][:2] == tete[0]):
                return sortie[:k]
    return sortie


def trouver(maitre, k, pris, dernier, seuil):
    """L'entrée du rapprochement la plus proche après la dernière trouvée, de même texte (seuil 1) ou presque.
    Chaque entrée garde le texte de chaque lecteur qui l'a dite : on compare à chacun."""
    ordre = list(range(dernier + 1, len(maitre))) + list(range(dernier, -1, -1))
    if seuil >= 1:  # un titre vide (clé vide) ne va qu'avec un titre vide
        return next((j for j in ordre if j not in pris and k in maitre[j]['cles']), None)
    if not k:
        return None
    meilleur, score = None, seuil
    for j in ordre:
        if j in pris:
            continue
        r = max(difflib.SequenceMatcher(None, k, c).ratio() for c in maitre[j]['cles'])
        if r > score:
            meilleur, score = j, r
    return meilleur


def variantes(texte):
    """Le texte, puis le même sans ce qui précède une virgule (NVDA : « Pour les écoles, property page, <titre> »)."""
    parts = texte.split(', ')
    return [texte] + [', '.join(parts[n:]) for n in range(1, min(4, len(parts))) if len(cle(', '.join(parts[n:]))) >= 4]


def rapprocher(listes):
    """Rapproche les titres des lecteurs : [{'cles', 'textes': {lecteur: texte}, 'par': {lecteur: [(niveau, texte, note)]}}]"""
    maitre = []
    for lecteur in ORDRE:
        titres = listes.get(lecteur) or []
        pris, dernier, i = set(), -1, 0

        def ranger(j, groupe):
            nonlocal dernier
            e = maitre[j]
            e['par'].setdefault(lecteur, []).extend(groupe)
            texte = ' '.join(t for _, t, _ in groupe)
            e['textes'].setdefault(lecteur, texte)
            e['cles'].add(cle(texte))
            pris.add(j)
            dernier = j

        def morceaux():
            """Des titres consécutifs qui, mis bout à bout, font exactement un titre déjà connu (VoiceOver sur iPhone).
            Jamais avec un titre vide : c'est un titre à part (un titre vide suivi d'un titre plein n'est pas un découpage)."""
            for fin in range(i + 1, min(i + 6, len(titres))):
                cles = [cle(t) for _, t, _ in titres[i:fin + 1]]
                if not all(cles):
                    return None
                j = trouver(maitre, ''.join(cles), pris, dernier, 1)
                if j is not None:
                    return fin, j
            return None

        while i < len(titres):
            t = titres[i][1]
            # 1. le même texte, ou le même sans ce qui précède une virgule
            j = next((x for x in (trouver(maitre, cle(v), pris, dernier, 1) for v in variantes(t)) if x is not None), None)
            trouve = (i, j) if j is not None else morceaux()  # 2. sinon, des morceaux mis bout à bout
            if not trouve:  # 3. sinon, presque le même texte
                j = trouver(maitre, cle(t), pris, dernier, 0.85)
                trouve = (i, j) if j is not None else None
            if trouve:
                fin, j = trouve
                ranger(j, titres[i:fin + 1]); i = fin + 1; continue
            # 4. titre nouveau : rangé après le dernier titre rapproché de ce lecteur
            maitre.insert(dernier + 1, {'cles': set(), 'textes': {}, 'par': {}})
            pris = {p + 1 if p > dernier else p for p in pris}
            ranger(dernier + 1, titres[i:i + 1]); i += 1
    return maitre


def cite(texte, n=220):
    if not any(c.isalnum() for c in texte):  # rien à entendre : on le dit, avec les caractères invisibles s'il y en a
        invisibles = sorted({f'U+{ord(c):04X}' for c in texte if not c.isspace()})
        return '(vide' + (f' : seulement {", ".join(invisibles)}' if invisibles else '') + ')'
    if len(texte) > n:
        debut, fin = texte[:n - 70].rsplit(' ', 1)[0], texte[-60:]
        texte = f'{debut} […] {fin.split(" ", 1)[1] if " " in fin else fin}'
    return f'« {texte} »'


def liste_noms(lecteurs):
    noms = [LECTEURS[l] for l in ORDRE if l in lecteurs]
    return noms[0] if len(noms) == 1 else ', '.join(noms[:-1]) + ' et ' + noms[-1]


def rapport_titres(page, out):
    lecteurs = [l for l in ORDRE if l in page['lecteurs']]
    listes = {l: titres_du_lecteur(l, page['lecteurs'][l]) for l in lecteurs}
    avec = [l for l in lecteurs if listes[l]]
    maitre = rapprocher(listes)
    differences = sauts = 0
    lignes = []
    precedent = None
    for e in maitre:
        texte = next((e['textes'][l] for l in AFFICHAGE if l in e['textes']), '')
        niveaux = {l: sorted({n for n, _, _ in v}) for l, v in e['par'].items()}
        tous_niveaux = {n for v in niveaux.values() for n in v}
        absents = [l for l in avec if l not in e['par']]
        morceaux = [l for l, v in e['par'].items() if len(v) > 1]
        notes = [l for l, v in e['par'].items() if any(x[2] for x in v)]
        # saut de niveau (RGAA 9.1) : d'après le niveau le plus souvent entendu pour chaque titre
        entendu = Counter(v[0][0] for v in e['par'].values()).most_common(1)[0][0]
        saut = f' Saut de niveau : du niveau {precedent} au niveau {entendu}.' if precedent and entendu > precedent + 1 else ''
        sauts += bool(saut)
        precedent = entendu
        if len(tous_niveaux) == 1 and not absents and not morceaux:
            n = next(iter(tous_niveaux))
            extra = '' if not notes else ' (' + ' ; '.join(f'{LECTEURS[l]} : {v[0][2]}' for l, v in e['par'].items() if v[0][2]) + ')'
            lignes.append(f'- {cite(texte)} : niveau {n} pour {liste_noms(e["par"])}{extra}.{saut}')
            continue
        differences += 1
        lignes.append(f'- {cite(texte)} : différence.{saut}')
        for l in ORDRE:
            if l in e['par']:
                v = e['par'][l]
                niv = ', '.join(str(n) for n in niveaux[l])
                d = f'niveau {niv}'
                if len(v) > 1:
                    d += f', en {len(v)} arrêts : ' + ', '.join(cite(t) for _, t, _ in v)
                note = ' ; '.join(sorted({x[2] for x in v if x[2]}))
                if note:
                    d += f' ({note})'
                lignes.append(f'  - {LECTEURS[l]} : {d}.')
            elif l in absents:
                lignes.append(f'  - {LECTEURS[l]} : pas dans son relevé (pas entendu, ou pas atteint).')
    sans = [l for l in lecteurs if not listes[l]]
    out.append('### Les titres, d\'un lecteur à l\'autre\n')
    out.append(f'{len(maitre)} titre(s) ; {len(maitre) - differences} où les lecteurs s\'accordent ; {differences} avec une'
               f' différence ; {sauts} saut(s) de niveau.' + (f' Aucun titre relevé pour {liste_noms(sans)}.' if sans else '')
               + '\n')
    out.extend(lignes)
    out.append('')
    page['sauts'] = sauts
    return differences


def rapport_lecteurs(page, out):
    out.append('### Ce que dit chaque lecteur\n')
    out.append('Mot pour mot, tiré des relevés des bancs. Les mots propres aux lecteurs (« heading », « link ») sont en'
               ' anglais, sauf pour VoiceOver sur iPhone quand il parle français.\n')
    for l in ORDRE:
        modes = page['lecteurs'].get(l)
        if not modes:
            continue
        out.append(f'#### {LECTEURS[l]}\n')
        titres = titres_du_lecteur(l, modes)
        source = 'liste des titres, touche H' if modes.get('titres') else 'lecture élément par élément'
        out.append(f'- Titres ({source}) : {len(titres)}.')
        for n, t, note in titres:
            out.append(f'  - niveau {n} : {cite(t)}' + (f' ({note})' if note else ''))
        if modes.get('tabulation'):
            tab = modes['tabulation']
            out.append(f'- Touche Tab : {len(tab)} appui(s) relevé(s) ; les 20 premiers :')
            for t, note in tab[:20]:
                out.append(f'  - {cite(t)}' + (f' ({note})' if note else ''))
        parc = modes.get('parcours') or []
        muets = [(t, note) for t, note in parc + (modes.get('tabulation') or []) if sans_nom(t)]
        if muets:
            out.append(f'- Dits sans nom (le lecteur ne dit que le rôle : bouton, lien, image) : {len(muets)} ; les 15 premiers :')
            for t, note in muets[:15]:
                out.append(f'  - {cite(t)}' + (f' ({note})' if note else ''))
        if parc:
            choisis = [(t, note) for t, note in parc if MOTIFS.search(t)]
            out.append(f'- Lecture élément par élément : {len(parc)} phrase(s) ; images, champs, cadres et liens'
                       f' « lightbox » : {len(choisis)}' + (' ; les 25 premiers :' if choisis else '.'))
            for t, note in choisis[:25]:
                out.append(f'  - {cite(t)}' + (f' ({note})' if note else ''))
        out.append('')


def lignes_lecture(p, presents):
    """Les lignes « Lue par », « Pas lue par » et « Pas dans les résultats de » d'une page, et ce qui manque, en bref
    pour le résumé. presents : les lecteurs qui ont au moins une page dans les résultats."""
    lus = []
    for l in ORDRE:
        if l in p['lecteurs']:
            m = p['lecteurs'][l]
            lus.append(f'{LECTEURS[l]} ({len(m.get("parcours", []))} phrase(s) lue(s)'
                       + (f', {len(titres_du_lecteur(l, m))} titre(s) à la touche H' if m.get('titres') else '')
                       + (f', {len(m["tabulation"])} appui(s) sur Tab' if m.get('tabulation') else '') + ')')
    lignes = [f'Lue par : {" ; ".join(lus) if lus else "aucun lecteur"}.\n']
    pas_lue = p.get('pas_lue', {})
    absents = [l for l in presents if l not in p['lecteurs'] and l not in pas_lue]
    manque = []
    if pas_lue:
        lignes.append('Pas lue par : ' + ' ; '.join(f'{LECTEURS[l]} ({pas_lue[l]} ; voir le journal du banc)'
                                                    for l in ORDRE if l in pas_lue) + '.\n')
        manque.append(f'pas lue par {liste_noms(pas_lue)}')
    if absents:
        lignes.append(f'Pas dans les résultats de : {liste_noms(absents)}.\n')
        manque.append(f'pas dans les résultats de {liste_noms(absents)}')
    return lignes, ' ; '.join(manque)


def main():
    if len(sys.argv) != 2:
        sys.exit('usage : python3 -I cote_a_cote.py <dossier des résultats déchiffrés> > rapport.md')
    pages = charger(sys.argv[1])
    if not pages:
        sys.exit(f'aucun relevé de banc trouvé dans {sys.argv[1]}')
    presents = []
    for l in ORDRE:
        n = sum(1 for p in pages.values() if l in p['lecteurs'])
        if n:
            presents.append(l)
            print(f'{LECTEURS[l]} : {n} page(s)', file=sys.stderr)
    ordre = sorted(pages, key=lambda k: (pages[k]['rang'], k))
    corps, resume = [], []
    for i, k in enumerate(ordre, 1):
        p = pages[k]
        corps.append(f'## {i}. {k}\n')
        if p['adresses']:
            adresses = ' ; '.join(f'{a} ({liste_noms(ls)})' for a, ls in p['adresses'].items())
            corps.append(f'Adresse(s) lue(s) : {adresses}.\n')
        else:  # page qu'aucun lecteur n'a lue
            corps.append(f'Adresse demandée : {" ; ".join(sorted(p.get("demandees", [])))}.\n')
        lignes, manque = lignes_lecture(p, presents)
        corps.extend(lignes)
        d = 0
        if p['lecteurs']:
            d = rapport_titres(p, corps)
            rapport_lecteurs(p, corps)
        resume.append(f'- {i}. {k} : {len(p["lecteurs"])} lecteur(s), {d} titre(s) avec une différence entre lecteurs,'
                      f' {p.get("sauts", 0)} saut(s) de niveau' + (f' ; {manque}' if manque else '') + '.')
    print('# Les lecteurs d\'écran côte à côte\n')
    print(f'Fait le {datetime.date.today().strftime("%d/%m/%Y")} par `cote_a_cote.py`, à partir de `{sys.argv[1]}`.'
          ' Pour chaque page : les titres, rapprochés d\'un lecteur à l\'autre, puis les mots de chaque lecteur. Le'
          ' rapprochement est automatique (textes comparés sans ponctuation, sans accents, sans les mots des lecteurs) :'
          ' c\'est une piste, à vérifier dans les mots des lecteurs, plus bas. « Pas dans son relevé » veut dire que le'
          ' lecteur ne l\'a pas dit, ou que sa lecture s\'est arrêtée avant (fin de page, nombre d\'éléments).\n')
    print('## Les pages\n')
    print('\n'.join(resume) + '\n')
    print('\n'.join(corps))


if __name__ == '__main__':
    main()
