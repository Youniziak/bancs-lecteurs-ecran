"""JAWS lit des pages dans Chrome, et le banc garde tout ce qu'il dit (machines Windows de GitHub).

Comment le banc entend JAWS, sans le modifier : JAWS parle avec la synthèse « Microsoft Speech API version 5 » et la
voix du banc (« Voix du banc », voir voix/voix_banc.cpp et README.md). Cette voix ne fait aucun son : chaque texte que
JAWS lui donne arrive dans sortie/parole.jsonl (voir voix/serveur_voix.js). Après chaque touche, le banc garde tout ce
qui est arrivé, jusqu'à un silence.

Les touches sont de vraies touches de Windows (SendInput), comme celles d'un clavier : Flèche bas (ligne suivante),
H (titre suivant), Tab. JAWS tourne en mode de démonstration : il s'arrête au bout de 40 minutes ; le banc s'arrête
avant (MINUTES_JAWS) et le marque, sans jamais contourner cette limite.

Variables d'environnement :
  LISTE         fichier (chemin depuis la racine du dépôt) avec une adresse par ligne, ou le nom d'une page de
                demo/ ; par défaut listes/essai.txt (pages aux fautes posées exprès)
  PAS           appuis sur Flèche bas au plus (80) ; TITRES : sur H (40) ; TABS : sur Tab (40)
  MODES         parcours,titres,tabulation
  FIN, FIN_TAB  expressions : le parcours (ou la tabulation) s'arrête sur ce qui les vérifie (début du pied de page)
  LOT, LOTS     partage de la liste entre machines (la machine LOT lit une page sur LOTS)
  CAPTURES      1 (captures d'écran) ou 0
  MINUTES_JAWS  minutes de lecture permises après le démarrage de JAWS (37)
Sortie : banc-jaws/sortie/ (journal_banc.txt, captures du démarrage, réglages de JAWS avant et après le choix de la
voix, et un dossier par page : jaws_chargement.txt, jaws_parcours.txt, jaws_titres.txt, jaws_tabulation.txt,
jaws_journal.jsonl).
Code de sortie : 0 si JAWS a été entendu et les pages lues ; 2 si le banc n'a pas entendu JAWS ; 1 pour une autre erreur.
"""
import ctypes
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import time
import traceback
from ctypes import wintypes
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
BANC = RACINE / 'banc-jaws'
SORTIE = BANC / 'sortie'
DEMO = RACINE / 'demo'
SORTIE.mkdir(parents=True, exist_ok=True)
PAROLE = SORTIE / 'parole.jsonl'

LISTE = os.environ.get('LISTE') or 'listes/essai.txt'
PAS = int(os.environ.get('PAS') or 80)
TITRES = int(os.environ.get('TITRES') or 40)
TABS = int(os.environ.get('TABS') or 40)
MODES = [m.strip() for m in (os.environ.get('MODES') or 'parcours,titres,tabulation').split(',')]
FIN = re.compile(os.environ['FIN'], re.I) if os.environ.get('FIN') else None
FIN_TAB = re.compile(os.environ['FIN_TAB'], re.I) if os.environ.get('FIN_TAB') else None
LOT = int(os.environ.get('LOT') or 0)
LOTS = int(os.environ.get('LOTS') or 1)
CAPTURES = (os.environ.get('CAPTURES') or '1') != '0'
MINUTES_JAWS = float(os.environ.get('MINUTES_JAWS') or 37)

T0 = time.time()
T_JAWS = None


def note(msg):
    """Une ligne du journal du banc, avec les secondes depuis le début (et depuis le démarrage de JAWS)."""
    j = f' / JAWS +{time.time() - T_JAWS:6.1f}s' if T_JAWS else ''
    ligne = f'[{time.time() - T0:7.1f}s{j}] {msg}'
    print(ligne, flush=True)
    with open(SORTIE / 'journal_banc.txt', 'a', encoding='utf-8') as f:
        f.write(ligne + '\n')


def reste_jaws():
    return MINUTES_JAWS * 60 - (time.time() - T_JAWS) if T_JAWS else MINUTES_JAWS * 60


# --- Ce que dit JAWS ---------------------------------------------------------------------------------------------

class Parole:
    """Relit sortie/parole.jsonl, où le serveur de la voix ajoute chaque texte reçu de JAWS."""

    def __init__(self, fichier):
        self.fichier = fichier
        self.pos = 0
        self.tout = []

    def nouveau(self):
        try:
            data = self.fichier.read_bytes()
        except FileNotFoundError:
            return []
        bloc = data[self.pos:]
        fin = bloc.rfind(b'\n')
        if fin < 0:
            return []
        self.pos += fin + 1
        msgs = [json.loads(l) for l in bloc[:fin + 1].decode('utf-8').splitlines() if l.strip()]
        self.tout += msgs
        return msgs

    def attendre(self, calme=0.8, maxi=8.0, mini=0.25):
        """Tout ce que JAWS dit à partir de maintenant, jusqu'à un silence de `calme` secondes (ou `maxi` sans rien)."""
        debut = time.time()
        time.sleep(mini)
        recu, dernier = [], None
        while True:
            n = self.nouveau()
            if n:
                recu += n
                dernier = time.time()
            maintenant = time.time()
            if dernier and maintenant - dernier >= calme:
                break
            if not recu and maintenant - debut >= maxi:
                break
            if maintenant - debut >= maxi + 10:
                break
            time.sleep(0.05)
        return [m['texte'] for m in recu if m['type'] == 'speech' and m['texte'].strip()]


def phrase(dit):
    """Ce que JAWS a dit après une touche, sur une ligne : chaque message de la voix (une phrase de JAWS) sans espaces en
    trop, séparé du suivant par « | »."""
    return ' | '.join(' '.join(d.split()) for d in dit if d.strip()) or '(rien de dit)'


# --- Le clavier : de vraies touches de Windows ---------------------------------------------------------------------

user32 = ctypes.WinDLL('user32', use_last_error=True)
INPUT_KEYBOARD, KEYEVENTF_EXTENDEDKEY, KEYEVENTF_KEYUP = 1, 0x1, 0x2


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [('wVk', wintypes.WORD), ('wScan', wintypes.WORD), ('dwFlags', wintypes.DWORD),
                ('time', wintypes.DWORD), ('dwExtraInfo', ctypes.c_size_t)]


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [('dx', wintypes.LONG), ('dy', wintypes.LONG), ('mouseData', wintypes.DWORD),
                ('dwFlags', wintypes.DWORD), ('time', wintypes.DWORD), ('dwExtraInfo', ctypes.c_size_t)]


class _UNION(ctypes.Union):
    _fields_ = [('ki', KEYBDINPUT), ('mi', MOUSEINPUT)]


class INPUT(ctypes.Structure):
    _fields_ = [('type', wintypes.DWORD), ('u', _UNION)]


VK = {'down': 0x28, 'up': 0x26, 'home': 0x24, 'end': 0x23, 'insert': 0x2D, 'ctrl': 0xA2, 'shift': 0xA0,
      'alt': 0xA4, 'tab': 0x09, 'enter': 0x0D, 'esc': 0x1B, 'space': 0x20, 'f6': 0x75, 'h': 0x48, 's': 0x53,
      't': 0x54, 'j': 0x4A, 'l': 0x4C, 'v': 0x56}
ETENDUES = {0x28, 0x26, 0x24, 0x23, 0x2D, 0x25, 0x27, 0x21, 0x22, 0x2E}


def _envoie(vk, haut=False):
    scan = user32.MapVirtualKeyW(vk, 0)
    flags = (KEYEVENTF_EXTENDEDKEY if vk in ETENDUES else 0) | (KEYEVENTF_KEYUP if haut else 0)
    inp = INPUT(type=INPUT_KEYBOARD, u=_UNION(ki=KEYBDINPUT(vk, scan, flags, 0, 0)))
    if user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(INPUT)) != 1:
        raise OSError(f'SendInput : erreur {ctypes.get_last_error()}')


def presse_papiers(texte):
    """Met un texte dans le presse-papiers de Windows (quelques essais : un autre programme peut l'occuper)."""
    import win32clipboard
    for essai in range(5):
        try:
            win32clipboard.OpenClipboard()
        except Exception:  # noqa: BLE001
            time.sleep(0.3)
            continue
        try:
            win32clipboard.EmptyClipboard()
            win32clipboard.SetClipboardText(texte, win32clipboard.CF_UNICODETEXT)
            return
        finally:
            win32clipboard.CloseClipboard()
    raise OSError('presse-papiers occupé')


def touches(*noms):
    """Appuie sur des touches ensemble, puis les relâche dans l'ordre inverse : touches('insert', 'ctrl', 's')."""
    vks = [VK[n] for n in noms]
    for v in vks:
        _envoie(v)
        time.sleep(0.04)
    for v in reversed(vks):
        _envoie(v, haut=True)
        time.sleep(0.04)


# --- Les fenêtres --------------------------------------------------------------------------------------------------

def fenetres():
    """Les fenêtres du bureau : (fenêtre, titre, classe, programme)."""
    import psutil
    from pywinauto import Desktop
    res = []
    for w in Desktop(backend='uia').windows():
        try:
            exe = psutil.Process(w.process_id()).exe()
        except Exception:  # noqa: BLE001
            exe = '?'
        try:
            res.append((w, w.window_text(), w.element_info.class_name, exe))
        except Exception:  # noqa: BLE001
            pass
    return res


def fenetres_fs():
    return [f for f in fenetres() if 'freedom scientific' in f[3].lower()]


def capture(nom):
    if not CAPTURES:
        return
    try:
        from PIL import ImageGrab
        ImageGrab.grab(all_screens=True).save(SORTIE / nom)
    except Exception as e:  # noqa: BLE001
        note(f'capture {nom} impossible : {e}')


def arbre(w, nom, maxi=400):
    """Écrit les éléments d'une fenêtre (type, nom), pour savoir quoi choisir la prochaine fois."""
    lignes = []
    try:
        for d in w.descendants()[:maxi]:
            try:
                lignes.append(f'{d.element_info.control_type}\t{d.window_text()!r}')
            except Exception:  # noqa: BLE001
                pass
    except Exception as e:  # noqa: BLE001
        lignes.append(f'erreur : {e}')
    (SORTIE / nom).write_text('\n'.join(lignes) + '\n', encoding='utf-8')


def cliquer(w, motifs, eviter=r'activat|buy|purchase|achet|restart|reboot|redémarr'):
    """Appuie (par UI Automation) sur le premier bouton dont le nom vérifie un motif, dans l'ordre des motifs.
    Jamais dans la fenêtre principale de JAWS (classe JFWUI2), ni sur les boutons de barre de titre : au deuxième
    essai, le banc y avait pris « Close » pour un bouton de dialogue, puis « OK », et JAWS s'était fermé."""
    if w.element_info.class_name == 'JFWUI2':
        return None
    try:
        boutons = [b for b in w.descendants(control_type='Button') if b.window_text().strip()
                   and b.parent().element_info.control_type != 'TitleBar']
    except Exception:  # noqa: BLE001
        return None
    for motif in motifs:
        for b in boutons:
            nom = b.window_text().strip()
            if re.search(motif, nom, re.I) and not (eviter and re.search(eviter, nom, re.I) and not re.search(r'later|plus tard', nom, re.I)):
                try:
                    b.invoke()
                except Exception:  # noqa: BLE001
                    b.click_input()
                return nom
    return None


def premier_plan():
    """Le programme de la fenêtre au premier plan."""
    import psutil
    hwnd = user32.GetForegroundWindow()
    pid = wintypes.DWORD()
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    try:
        return psutil.Process(pid.value).name()
    except Exception:  # noqa: BLE001
        return '?'


# --- JAWS -----------------------------------------------------------------------------------------------------------

def trouver_jaws():
    exes = sorted(glob.glob(r'C:\Program Files\Freedom Scientific\JAWS\*\jfw.exe'))
    if not exes:
        raise RuntimeError('jfw.exe introuvable : JAWS est-il installé ?')
    return Path(exes[-1])


def version_fichier(exe):
    try:
        import win32api
        info = win32api.GetFileVersionInfo(str(exe), '\\')
        ms, ls = info['FileVersionMS'], info['FileVersionLS']
        return f'{ms >> 16}.{ms & 0xFFFF}.{ls >> 16}.{ls & 0xFFFF}'
    except Exception as e:  # noqa: BLE001
        return f'? ({e})'


def copier_reglages(etiquette):
    """Copie les fichiers de réglages de JAWS (pour trouver où il garde le choix de la voix)."""
    dest = SORTIE / f'reglages_jaws_{etiquette}'
    for motif in [r'C:\ProgramData\Freedom Scientific\JAWS\*\Settings\enu\*',
                  os.path.expandvars(r'%APPDATA%\Freedom Scientific\JAWS\*\Settings\**\*'),
                  r'C:\ProgramData\Freedom Scientific\JAWS\*\Settings\VoiceProfiles\*']:
        for f in glob.glob(motif, recursive=True):
            p = Path(f)
            if p.is_file() and p.suffix.lower() in ('.jcf', '.jkm', '.vpf', '.ini', '.jsi', '.qs'):
                cible = dest / p.drive.rstrip(':') / Path(*p.parts[1:])
                cible.parent.mkdir(parents=True, exist_ok=True)
                try:
                    shutil.copy2(p, cible)
                except Exception:  # noqa: BLE001
                    pass


def regler_jcf(chemin, reglages):
    """Écrit des réglages dans un fichier de configuration de JAWS (.jcf, comme un .ini) : {section: {clé: valeur}}.
    Les autres lignes du fichier restent telles quelles."""
    lignes = chemin.read_text(encoding='utf-8', errors='replace').splitlines() if chemin.exists() else []
    for section, cles in reglages.items():
        debut = next((i for i, l in enumerate(lignes) if l.strip().lower() == f'[{section.lower()}]'), None)
        if debut is None:
            lignes += [f'[{section}]'] + [f'{k}={v}' for k, v in cles.items()]
            continue
        fin = next((i for i in range(debut + 1, len(lignes)) if lignes[i].strip().startswith('[')), len(lignes))
        for k, v in cles.items():
            i = next((j for j in range(debut + 1, fin) if lignes[j].split('=', 1)[0].strip().lower() == k.lower()), None)
            if i is None:
                lignes.insert(fin, f'{k}={v}')
                fin += 1
            else:
                lignes[i] = f'{k}={v}'
    chemin.parent.mkdir(parents=True, exist_ok=True)
    chemin.write_text('\n'.join(lignes) + '\n', encoding='utf-8')


def preparer_voix_jaws():
    """Avant de démarrer JAWS : choisir le profil de voix « SAPI 5X 64 » (synthèse SAPI 5 en 64 bits), dans les réglages
    de l'utilisateur. Le fichier commun Default.JCF dit : « Synthesizer=Synth1 », « Available synthesizers are listed in
    JfW.INI », et « [Voice Profiles] ActiveVoiceProfileName=Eloquence » ; le profil « SAPI 5X 64.vpf » dit
    « PrimarySynthesizer=SAPI 5X 64 ». Les fichiers JFW.INI sont gardés dans la sortie, pour la suite."""
    synth = None
    for f in glob.glob(r'C:\Program Files\Freedom Scientific\JAWS\*\**\JFW.INI', recursive=True) + \
            glob.glob(r'C:\ProgramData\Freedom Scientific\JAWS\*\**\JFW.INI', recursive=True):
        p = Path(f)
        cible = SORTIE / 'jfw_ini' / p.drive.rstrip(':') / Path(*p.parts[1:])
        cible.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, cible)
        for l in p.read_text(encoding='utf-8', errors='replace').splitlines():
            m = re.match(r'\s*(Synth\d+)\s*=\s*(.*)$', l, re.I)
            if m and re.search(r'sapi\s*5x?\s*64', m.group(2), re.I) and not synth:
                synth = m.group(1)
                note(f'JFW.INI ({p}) : {l.strip()}')
    reglages = {'Voice Profiles': {'ActiveVoiceProfileName': 'SAPI 5X 64'}}
    if synth:
        reglages['options'] = {'Synthesizer': synth}
    for jcf in glob.glob(os.path.expandvars(r'%APPDATA%\Freedom Scientific\JAWS\*\Settings\enu')) or \
            [os.path.expandvars(r'%APPDATA%\Freedom Scientific\JAWS\2026\Settings\enu')]:
        regler_jcf(Path(jcf) / 'DEFAULT.JCF', reglages)
        note(f'réglages de JAWS écrits dans {jcf}\\DEFAULT.JCF : {reglages}')


def api_jaws():
    """L'interface officielle de JAWS pour les programmes (FSAPI) : faire dire un texte, lancer un script."""
    import win32com.client
    return win32com.client.Dispatch('FreedomSci.JawsApi')


def demarrer_jaws():
    global T_JAWS
    exe = trouver_jaws()
    note(f'JAWS : {exe}, version {version_fichier(exe)}')
    # Par le shell de Windows (ShellExecute), pas par CreateProcess : un lecteur d'écran a le droit « uiAccess », que
    # CreateProcess refuse (premier essai : « [WinError 740] The requested operation requires elevation »).
    os.startfile(str(exe))
    T_JAWS = time.time()
    note('JAWS démarré ; le mode de démonstration commence')
    vus, n, calme = set(), 0, 0
    fin = time.time() + 150
    while time.time() < fin:
        time.sleep(1)
        fs = [f for f in fenetres_fs() if f[1].strip()]
        for w, titre, classe, exe_ in fs:
            cle = (titre, classe)
            if cle not in vus:
                vus.add(cle)
                n += 1
                note(f'fenêtre de JAWS : « {titre} » (classe {classe}, {Path(exe_).name})')
                capture(f'demarrage_{n:02d}.png')
                arbre(w, f'demarrage_{n:02d}_elements.txt')
        clic = None
        for w, titre, classe, exe_ in fs:
            clic = cliquer(w, [r'40', r'later|plus tard', r'continue|continuer|^run|démarrer|start',
                               r'^ok$', r'close|fermer|cancel|annuler|skip|no thanks|non merci|^no$|^non$'])
            if clic:
                note(f'  bouton « {clic} » dans « {titre} »')
                break
        calme = 0 if clic else calme + 1
        if calme >= 10 and time.time() - T_JAWS > 25:
            break
    capture('demarrage_fin.png')
    note('fenêtres après le démarrage : ' + ' ; '.join(f'« {t} » ({Path(e).name})' for _, t, _, e in fenetres() if t.strip()))


def lire_cles_jaws():
    """Les touches de JAWS et leurs scripts (default.jkm), pour lancer un script par FSAPI si une touche ne passe pas."""
    cles = {}
    for f in glob.glob(r'C:\ProgramData\Freedom Scientific\JAWS\*\Settings\enu\default.jkm'):
        for l in Path(f).read_text(encoding='utf-8', errors='replace').splitlines():
            if '=' in l and not l.startswith(';'):
                k, v = l.split('=', 1)
                cles.setdefault(k.strip().lower(), v.strip())
    return cles


def passer_a_la_voix_du_banc(parole):
    """Choisit la synthèse « Microsoft Speech API version 5 » dans JAWS, puis vérifie, par un texte posé exprès (dit par
    FSAPI), que le banc entend JAWS. Rend True si le texte posé est arrivé."""
    copier_reglages('avant')
    try:
        api = api_jaws()
        note('FSAPI (FreedomSci.JawsApi) : disponible')
    except Exception as e:  # noqa: BLE001
        api = None
        note(f'FSAPI indisponible : {e}')

    def entendu(texte):
        parole.nouveau()
        if api:
            try:
                api.SayString(texte, True)
            except Exception as e:  # noqa: BLE001
                note(f'SayString : {e}')
        dit = parole.attendre(calme=1.0, maxi=6)
        note(f'texte posé « {texte} » : entendu {dit!r}')
        # tout ce qui est arrivé, recollé : JAWS peut donner un mot par morceau (« Avant », « le », « choix »…)
        joint = ' '.join(' '.join(dit).split()).lower()
        return texte.lower().rstrip('.') in joint

    if entendu('Avant le choix de la voix.'):
        note('le banc entend déjà JAWS (la synthèse SAPI 5 était déjà choisie)')
        return True

    cles = lire_cles_jaws()
    (SORTIE / 'touches_jaws.txt').write_text('\n'.join(f'{k}={v}' for k, v in sorted(cles.items())) + '\n', encoding='utf-8')
    script = next((v for k, v in cles.items() if re.fullmatch(r'jawskey\+control\+s|control\+jawskey\+s|insert\+control\+s', k)), None)
    note(f'script de JAWS pour Insertion+Ctrl+S : {script}')

    for essai in ('touches', 'fsapi'):
        avant = {(t, c) for _, t, c, _ in fenetres_fs()}
        if essai == 'touches':
            note('Insertion+Ctrl+S (choisir un synthétiseur), en vraies touches')
            touches('insert', 'ctrl', 's')
        else:
            if not (api and script):
                continue
            note(f'FSAPI RunScript({script})')
            try:
                api.RunScript(script)
            except Exception as e:  # noqa: BLE001
                note(f'RunScript : {e}')
        time.sleep(3)
        nouvelles = [f for f in fenetres_fs() if (f[1], f[2]) not in avant and f[1].strip()]
        capture(f'synthetiseur_{essai}.png')
        if not nouvelles:
            note(f'aucune fenêtre ne s\'ouvre ({essai})')
            continue
        for w, titre, classe, _ in nouvelles:
            note(f'fenêtre : « {titre} » ({classe})')
            arbre(w, f'synthetiseur_{essai}_elements.txt')
            choix = None
            for type_ in ('ListItem', 'RadioButton', 'TreeItem', 'DataItem'):
                try:
                    for el in w.descendants(control_type=type_):
                        if re.search(r'sapi|speech api|microsoft speech', el.window_text(), re.I):
                            choix = el
                            break
                except Exception:  # noqa: BLE001
                    pass
                if choix:
                    break
            if not choix:
                try:
                    for c in w.descendants(control_type='ComboBox'):
                        c.expand()
                        time.sleep(0.5)
                        for el in c.descendants(control_type='ListItem'):
                            if re.search(r'sapi|speech api|microsoft speech', el.window_text(), re.I):
                                choix = el
                                break
                        if choix:
                            break
                except Exception as e:  # noqa: BLE001
                    note(f'liste déroulante : {e}')
            if not choix:
                note('pas de synthèse SAPI 5 dans cette fenêtre')
                cliquer(w, [r'cancel|annuler|close|fermer'])
                continue
            note(f'choix : « {choix.window_text()} »')
            try:
                choix.select()
            except Exception:  # noqa: BLE001
                choix.click_input()
            time.sleep(0.5)
            capture(f'synthetiseur_{essai}_choisi.png')
            ok = cliquer(w, [r'^ok$', r'^(apply|appliquer)$'])
            note(f'bouton : {ok}')
            time.sleep(4)
            for w2, t2, c2, _ in fenetres_fs():
                if (t2, c2) not in avant and t2.strip() and (t2, c2) != (titre, classe):
                    note(f'autre fenêtre après le choix : « {t2} »')
                    arbre(w2, f'synthetiseur_{essai}_apres_elements.txt')
                    capture(f'synthetiseur_{essai}_apres.png')
                    cliquer(w2, [r'^ok$', r'^yes$|^oui$', r'close|fermer'])
            if entendu('Le banc entend JAWS.'):
                copier_reglages('apres')
                return True
    copier_reglages('apres')
    return False


# --- Les pages ------------------------------------------------------------------------------------------------------

def pages():
    lignes = [l.strip() for l in (RACINE / LISTE).read_text(encoding='utf-8').splitlines()]
    lignes = [l for l in lignes if l and not l.startswith('#')]
    res = []
    for i, l in enumerate(lignes):
        if i % LOTS != LOT:
            continue
        web = re.match(r'https?://', l)
        if web:
            from urllib.parse import urlparse
            court = urlparse(l).path.strip('/') or 'accueil'
            if 'webzine.okeenea' in l:
                court = 'webzine_' + court
            elif 'inclusivecitymaker' in l:
                court = 'icm_' + court
        else:
            court = re.sub(r'\.html$', '', l)
        nom = f'{i + 1:02d}_' + re.sub(r'[^a-z0-9-]+', '_', court, flags=re.I)[:60]
        adresse = l if web else (DEMO / l).as_uri()
        res.append({'adresse': adresse, 'nom': nom, 'dossier': SORTIE / nom})
    return res


def ecrit(dossier, f, lignes):
    (dossier / f).write_text('\n'.join(lignes) + '\n', encoding='utf-8')


class Banc:
    def __init__(self, parole):
        self.parole = parole
        self.chrome = None

    def fenetre_chrome(self):
        for w, titre, _, exe in fenetres():
            if exe.lower().endswith('chrome.exe') and titre.strip():
                return w
        return None

    def premier_plan_chrome(self):
        if premier_plan().lower() == 'chrome.exe':
            return
        w = self.fenetre_chrome()
        note(f'premier plan : {premier_plan()} ; Chrome remis au premier plan')
        if w:
            try:
                w.set_focus()
            except Exception as e:  # noqa: BLE001
                note(f'set_focus : {e}')
        time.sleep(0.5)

    def touche(self, *noms, calme=0.8, maxi=6.0):
        self.premier_plan_chrome()
        self.parole.nouveau()
        touches(*noms)
        return self.parole.attendre(calme=calme, maxi=maxi)

    def refuser_cookies(self, page):
        for fois in range(3):
            for motif in (r'non merci', r'tout refuser|refuser tout|reject all'):
                b = page.get_by_role('button', name=re.compile(motif, re.I)).first
                try:
                    if b.count():
                        b.click(timeout=3000)
                        time.sleep(1.5)
                        return motif
                except Exception:  # noqa: BLE001
                    pass
            time.sleep(1.5)
        return None

    def ouvrir(self, page, cible):
        """Ouvre la page comme une personne : Ctrl+L, l'adresse collée, Entrée ; Chrome met alors le focus dans la page.
        Avec page.goto, le focus restait dans la barre d'adresse, où la tabulation de la page d'avant l'avait laissé :
        les touches allaient à la barre d'adresse (exécution 48753286471)."""
        self.premier_plan_chrome()
        presse_papiers(cible['adresse'])
        touches('ctrl', 'l')
        time.sleep(0.6)
        touches('ctrl', 'v')
        time.sleep(0.6)
        self.parole.attendre(calme=0.6, maxi=3)      # ce que JAWS dit de la barre d'adresse : pas gardé
        self.parole.nouveau()
        try:
            with page.expect_event('load', timeout=60000):
                touches('enter')
        except Exception as e:  # noqa: BLE001
            raison = re.sub(r'\s+', ' ', str(e))[:150]
            note(f'{cible["nom"]} : la barre d\'adresse n\'a pas ouvert la page ({raison}) ; '
                 'ouverte par Playwright, puis Échap et F6 pour aller dans la page')
            page.goto(cible['adresse'], wait_until='load')
            touches('esc')
            touches('f6')
        time.sleep(1.5)
        cookies = self.refuser_cookies(page)
        self.premier_plan_chrome()
        if cookies:
            # La fenêtre des cookies est fermée par un clic du banc. Si JAWS était dedans, sa vue de la page restait
            # vide (« blank », « There are no headings on this page. » sur la page des podcasts, exécution
            # 48757268757). Insertion+Échap : la commande de JAWS qui rafraîchit sa vue de l'écran.
            time.sleep(1)
            touches('insert', 'esc')
        dit = self.parole.attendre(calme=2.0, maxi=12)
        touches('ctrl')                      # Ctrl arrête la parole de JAWS (la lecture automatique de la page)
        self.parole.attendre(calme=0.6, maxi=2)
        return dit, cookies

    def lire(self, page, cible):
        d = cible['dossier']
        d.mkdir(parents=True, exist_ok=True)
        debut_parole = len(self.parole.tout)
        compte = {'parcours': 0, 'titres': 0, 'tabulation': 0}
        dit, cookies = self.ouvrir(page, cible)
        ecrit(d, 'jaws_chargement.txt', [f'=== jaws : {cible["adresse"]} : ce que JAWS dit au chargement de la page '
                                         f'(cookies : {cookies or "rien à refuser"}) ===']
              + [f'{i}\t{" ".join(t.split())}' for i, t in enumerate(dit, 1)])
        if CAPTURES:
            page.screenshot(path=str(d / 'jaws_page.png'))
        if 'parcours' in MODES and PAS:
            lignes = [f'=== jaws : {cible["adresse"]} : flèche bas (ligne suivante), {PAS} fois au plus ===']
            dit = self.touche('ctrl', 'home')
            lignes.append(f'0\t{phrase(dit)}')
            avant, pareil = None, 0
            for i in range(1, PAS + 1):
                if reste_jaws() < 30:
                    lignes.append('=== arrêt du banc : fin du temps de démonstration de JAWS ===')
                    break
                dit = self.touche('down')
                p = phrase(dit)
                lignes.append(f'{i}\t{p}')
                compte['parcours'] = i
                if FIN and FIN.search(p):
                    lignes.append('=== arrêt du banc : début du pied de page ===')
                    break
                pareil = pareil + 1 if p == avant else 0
                avant = p
                if pareil >= 4 or re.fullmatch(r'(bottom|bas de page|end of page)\.?', p.strip(), re.I):
                    lignes.append('=== arrêt du banc : bout de la page ===')
                    break
                if i % 40 == 0:
                    ecrit(d, 'jaws_parcours.txt', lignes)
                    capture(f'{cible["nom"]}_ligne_{i}.png')
            ecrit(d, 'jaws_parcours.txt', lignes)
        if 'titres' in MODES and TITRES and reste_jaws() > 60:
            lignes = [f'=== jaws : {cible["adresse"]} : touche H (titre suivant) ===']
            self.touche('ctrl', 'home')
            avant, pareil = None, 0
            for i in range(1, TITRES + 1):
                dit = self.touche('h')
                p = phrase(dit)
                lignes.append(f'{i}\t{p}')
                compte['titres'] = i
                if re.search(r'no more headings|pas d.autre titre|aucun titre', p, re.I):
                    break
                if re.search(r'wrapping to top|retour au début', p, re.I):     # JAWS repart du premier titre
                    lignes.append('=== arrêt du banc : JAWS repart du premier titre ===')
                    break
                pareil = pareil + 1 if p == avant else 0
                avant = p
                if pareil >= 2:
                    break
            ecrit(d, 'jaws_titres.txt', lignes)
        if 'tabulation' in MODES and TABS and reste_jaws() > 60:
            self.ouvrir(page, cible)
            lignes = [f'=== jaws : {cible["adresse"]} : touche Tab, {TABS} fois au plus ===']
            annonces = []
            for i in range(1, TABS + 1):
                if reste_jaws() < 30:
                    lignes.append('=== arrêt du banc : fin du temps de démonstration de JAWS ===')
                    break
                dit = self.touche('tab')
                p = phrase(dit)
                lignes.append(f'{i}\t{p}')
                compte['tabulation'] = i
                if FIN_TAB and FIN_TAB.search(p):
                    lignes.append('=== arrêt du banc : premier lien du pied de page ===')
                    break
                if re.search(r'address and search bar|barre d.adresse|tool ?bar|google chrome|tab search', p, re.I):
                    lignes.append('=== arrêt du banc : Tab est sorti de la page ===')
                    break
                annonces.append(p)
                if len(annonces) >= 8 and len(set(annonces[-8:])) == 1:
                    lignes.append('=== arrêt du banc : Tab tourne en rond ===')
                    break
            ecrit(d, 'jaws_tabulation.txt', lignes)
        with open(d / 'jaws_journal.jsonl', 'w', encoding='utf-8') as f:
            for m in self.parole.tout[debut_parole:]:
                f.write(json.dumps(m, ensure_ascii=False) + '\n')
        return compte


def main():
    note(f'banc JAWS : liste {LISTE}, lot {LOT + 1}/{LOTS}, modes {MODES}, {MINUTES_JAWS} minutes de JAWS au plus')
    serveur = subprocess.Popen(['node', str(BANC / 'voix' / 'serveur_voix.js'), str(PAROLE)])
    time.sleep(2)
    parole = Parole(PAROLE)
    code = 0
    try:
        preparer_voix_jaws()
        demarrer_jaws()
        if not passer_a_la_voix_du_banc(parole):
            note('LE BANC N\'ENTEND PAS JAWS : arrêt (voir les captures et les fichiers *_elements.txt)')
            return 2
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            nav = p.chromium.launch(channel='chrome', headless=False,
                                    args=['--start-maximized', '--force-renderer-accessibility', '--no-first-run',
                                          '--no-default-browser-check', '--disable-features=Translate'])
            ctx = nav.new_context(no_viewport=True, locale='fr-FR')
            page = ctx.new_page()
            index = SORTIE / 'jaws_index.tsv'
            index.write_text('page\tadresse\tparcours\ttitres\ttabulation\tsecondes\terreur\n', encoding='utf-8')
            for cible in pages():
                if reste_jaws() < 150:
                    note(f'{cible["nom"]} : pas lue, le temps de démonstration de JAWS finit')
                    with open(index, 'a', encoding='utf-8') as f:
                        f.write(f'{cible["nom"]}\t{cible["adresse"]}\t0\t0\t0\t0\tpas lue (fin des 40 minutes de JAWS)\n')
                    continue
                debut, erreur, compte = time.time(), '', {'parcours': 0, 'titres': 0, 'tabulation': 0}
                try:
                    compte = Banc(parole).lire(page, cible)
                except Exception as e:  # noqa: BLE001
                    erreur = re.sub(r'\s+', ' ', str(e))[:200]
                    note(traceback.format_exc())
                    code = 1
                with open(index, 'a', encoding='utf-8') as f:
                    f.write('\t'.join(map(str, [cible['nom'], cible['adresse'], compte['parcours'], compte['titres'],
                                                compte['tabulation'], round(time.time() - debut), erreur])) + '\n')
                note(f'{cible["nom"]} : parcours {compte["parcours"]}, titres {compte["titres"]}, '
                     f'tabulation {compte["tabulation"]}{", ERREUR " + erreur if erreur else ""}')
            nav.close()
    except Exception:  # noqa: BLE001
        note(traceback.format_exc())
        code = 1
    finally:
        capture('fin.png')
        serveur.terminate()
    return code


if __name__ == '__main__':
    sys.exit(main())
