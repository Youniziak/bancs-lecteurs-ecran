#!/usr/bin/env python3
# Banc VoiceOver sur un vrai iPhone, chez BrowserStack (App Automate, tests XCUITest) : envoie l'application vide et le
# test du banc, lance la lecture sur un iPhone, attend la fin, puis rapatrie le paquet de résultats (.xcresult) et les
# journaux. Bibliothèque standard de Python seulement.
#
# Identifiants : variables BROWSERSTACK_USERNAME et BROWSERSTACK_ACCESS_KEY (secrets du dépôt, mis par Kévin ; jamais
# écrits dans le journal). Adresse de l'API : BROWSERSTACK_API (https://api-cloud.browserstack.com par défaut ; une
# autre adresse sert aux essais, avec un faux serveur).
#
# Usage :
#   browserstack.py envoyer <application.ipa> <test.zip> <etat.json>
#   browserstack.py lancer <etat.json> <appareil> <local: oui|non> [langue] [locale]
#   browserstack.py attendre <etat.json> [minutes]
#   browserstack.py rapatrier <etat.json> <dossier>
#   browserstack.py releves <dossier>
# etat.json garde, d'une étape à l'autre, les adresses de l'application et du test, puis le numéro de la build.
# Ce que la sortie doit montrer : « application envoyée », « test envoyé », « build lancée », puis l'état de la build
# quand il change, et « build finie : done » (ou failed, timeout) ; puis les fichiers rapatriés.
import base64
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
import zipfile
from pathlib import Path

API = os.environ.get("BROWSERSTACK_API", "https://api-cloud.browserstack.com").rstrip("/")
NOM = os.environ.get("BROWSERSTACK_USERNAME", "")
CLE = os.environ.get("BROWSERSTACK_ACCESS_KEY", "")
# Attente entre deux questions sur l'état de la build, en secondes (30 ; moins pour les essais avec un faux serveur).
PAUSE = float(os.environ.get("BROWSERSTACK_PAUSE", "30"))
API_HOTE = urllib.parse.urlsplit(API).hostname
# États d'une build qui ne bougeront plus. Tout autre état (running, queued…), même inconnu, fait attendre : mieux vaut
# attendre trop que rapatrier une build pas finie.
FINIS = {"done", "failed", "error", "errored", "timedout", "timeout", "passed", "skipped", "stopped", "completed",
         "cancelled", "canceled"}


def chez_browserstack(url):
    """Les identifiants ne partent que vers l'API de BrowserStack (ou vers le faux serveur des essais)."""
    hote = urllib.parse.urlsplit(url).hostname or ""
    return hote == API_HOTE or hote == "browserstack.com" or hote.endswith(".browserstack.com")


class Redirection(urllib.request.HTTPRedirectHandler):
    """Suit une redirection sans y renvoyer les identifiants quand elle mène à un autre serveur. Un lien de
    téléchargement peut renvoyer vers un espace de stockage, qui n'a pas à les recevoir, et qui refuse une double
    authentification. Seule, la bibliothèque standard les renverrait."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        nouvelle = super().redirect_request(req, fp, code, msg, headers, newurl)
        if nouvelle is not None and urllib.parse.urlsplit(newurl).hostname != urllib.parse.urlsplit(req.full_url).hostname:
            nouvelle.remove_header("Authorization")
        return nouvelle


OUVREUR = urllib.request.build_opener(Redirection)


def masquer(texte):
    """Retire les identifiants d'un texte avant de l'écrire dans le journal."""
    for secret in (NOM, CLE):
        if secret:
            texte = texte.replace(secret, "***")
    return texte


def requete(methode, chemin, corps=None, type_corps=None, brut=False, delai=120):
    """Appelle l'API ; rend le JSON (ou les octets si brut). Arrête le script, en l'expliquant, si l'API refuse."""
    if not NOM or not CLE:
        sys.exit("secrets absents : BROWSERSTACK_USERNAME et BROWSERSTACK_ACCESS_KEY doivent être dans les secrets du dépôt")
    url = chemin if chemin.startswith("http") else API + chemin
    entete = {}
    if chez_browserstack(url):
        entete["Authorization"] = "Basic " + base64.b64encode(f"{NOM}:{CLE}".encode()).decode()
    if type_corps:
        entete["Content-Type"] = type_corps
    req = urllib.request.Request(url, data=corps, headers=entete, method=methode)
    try:
        with OUVREUR.open(req, timeout=delai) as r:
            donnees = r.read()
    except urllib.error.HTTPError as e:
        texte = e.read().decode("utf-8", "replace")[:800]
        sys.exit(masquer(f"refus de l'API : {methode} {url.replace(API, '')} -> HTTP {e.code} : {texte}"))
    except urllib.error.URLError as e:
        sys.exit(masquer(f"API injoignable : {methode} {url.replace(API, '')} : {e.reason}"))
    return donnees if brut else json.loads(donnees.decode("utf-8") or "{}")


def envoyer_fichier(chemin_api, fichier):
    """Envoi d'un fichier en multipart/form-data, champ « file »."""
    limite = "banc" + uuid.uuid4().hex
    nom = Path(fichier).name
    corps = (f"--{limite}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"{nom}\"\r\n"
             f"Content-Type: application/octet-stream\r\n\r\n").encode() + Path(fichier).read_bytes() + f"\r\n--{limite}--\r\n".encode()
    return requete("POST", chemin_api, corps, f"multipart/form-data; boundary={limite}", delai=600)


def lire_etat(fichier):
    return json.loads(Path(fichier).read_text(encoding="utf-8")) if Path(fichier).exists() else {}


def ecrire_etat(fichier, etat):
    Path(fichier).write_text(json.dumps(etat, ensure_ascii=False, indent=1), encoding="utf-8")


def envoyer(ipa, test, fichier_etat):
    etat = lire_etat(fichier_etat)
    r = envoyer_fichier("/app-automate/xcuitest/v2/app", ipa)
    etat["app_url"] = r.get("app_url") or sys.exit(masquer(f"pas d'app_url dans la réponse : {r}"))
    print(f"application envoyée : {etat['app_url']}")
    r = envoyer_fichier("/app-automate/xcuitest/v2/test-suite", test)
    etat["test_suite_url"] = r.get("test_suite_url") or sys.exit(masquer(f"pas de test_suite_url dans la réponse : {r}"))
    print(f"test envoyé : {etat['test_suite_url']}")
    ecrire_etat(fichier_etat, etat)


def lancer(fichier_etat, appareil, local, langue="", locale=""):
    etat = lire_etat(fichier_etat)
    corps = {
        "app": etat["app_url"],
        "testSuite": etat["test_suite_url"],
        "devices": [appareil],
        "local": local == "oui",
        "enableResultBundle": True,
        "deviceLogs": True,
        "video": True,
        # Le test attend parfois une vingtaine de secondes (Safari, VoiceOver) : 5 minutes sans rien, c'est un blocage.
        "idleTimeout": 300,
        "project": "banc_voiceover_ios",
        "buildTag": "vrai_iphone",
    }
    if langue:
        corps["language"] = langue
    if locale:
        corps["locale"] = locale
    r = requete("POST", "/app-automate/xcuitest/v2/build", json.dumps(corps).encode(), "application/json")
    etat["build_id"] = r.get("build_id") or sys.exit(masquer(f"pas de build_id dans la réponse : {r}"))
    etat["appareil"] = appareil
    print(f"build lancée : {etat['build_id']} ({appareil}, tests locaux : {local})")
    ecrire_etat(fichier_etat, etat)


def sessions(build):
    """Les numéros de session de la réponse « état de la build », où qu'ils soient rangés."""
    trouves = []

    def parcourir(x, sous_sessions=False):
        if isinstance(x, dict):
            if sous_sessions and isinstance(x.get("id"), str):
                trouves.append(x["id"])
            for k, v in x.items():
                parcourir(v, k == "sessions")
        elif isinstance(x, list):
            for v in x:
                parcourir(v, sous_sessions)

    parcourir(build)
    return list(dict.fromkeys(trouves))


def attendre(fichier_etat, minutes=45):
    etat = lire_etat(fichier_etat)
    debut = time.time()
    avant = None
    while True:
        build = requete("GET", f"/app-automate/xcuitest/v2/builds/{etat['build_id']}")
        statut = str(build.get("status", "?"))
        if statut != avant:
            print(f"{time.strftime('%H:%M:%S')} build : {statut}", flush=True)
            avant = statut
        if statut.lower() in FINIS:
            break
        if time.time() - debut > minutes * 60:
            print(f"plus de {minutes} minutes : le banc n'attend plus (la build continue chez BrowserStack)")
            break
        time.sleep(PAUSE)
    etat["statut"] = statut
    etat["duree"] = build.get("duration")
    etat["sessions"] = sessions(build)
    ecrire_etat(fichier_etat, etat)
    Path(fichier_etat).with_name("build.json").write_text(json.dumps(build, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"build finie : {statut} ; durée : {build.get('duration')} ; sessions : {len(etat['sessions'])}")


def liens(x, cles=("instrumentation_log", "device_log")):
    """Les adresses des journaux dans la réponse « détails de la session »."""
    trouves = []
    if isinstance(x, dict):
        for k, v in x.items():
            if k in cles and isinstance(v, str) and v.startswith("http"):
                trouves.append((k, v))
            else:
                trouves += liens(v, cles)
    elif isinstance(x, list):
        for v in x:
            trouves += liens(v, cles)
    return trouves


def rapatrier(fichier_etat, dossier):
    etat = lire_etat(fichier_etat)
    build_id = etat["build_id"]
    for s in etat.get("sessions", []):
        d = Path(dossier) / s
        d.mkdir(parents=True, exist_ok=True)
        details = requete("GET", f"/app-automate/xcuitest/v2/builds/{build_id}/sessions/{s}")
        (d / "session.json").write_text(json.dumps(details, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"session {s} : détails gardés")
        # Le paquet de résultats peut arriver un peu après la fin de la build : quatre essais.
        paquet = None
        for essai in range(1, 5):
            try:
                paquet = requete("GET", f"/app-automate/xcuitest/v2/builds/{build_id}/sessions/{s}/resultbundle", brut=True, delai=600)
                break
            except SystemExit as e:
                print(f"session {s} : pas de paquet de résultats, essai {essai} sur 4 ({e})")
                if essai < 4:
                    time.sleep(PAUSE)
        if paquet is not None:
            (d / "resultbundle.zip").write_bytes(paquet)
            try:
                with zipfile.ZipFile(d / "resultbundle.zip") as z:
                    z.extractall(d / "resultbundle")
                print(f"session {s} : paquet de résultats gardé ({len(paquet)} octets)")
            except zipfile.BadZipFile:
                print(f"session {s} : le paquet de résultats n'est pas un zip")
        for n, (genre, url) in enumerate(liens(details), 1):
            try:
                (d / f"{genre}_{n}.log").write_bytes(requete("GET", url, brut=True, delai=300))
                print(f"session {s} : {genre} {n} gardé")
            except SystemExit as e:
                print(f"session {s} : {genre} {n} pas rapatrié ({e})")


def releves(dossier):
    """Les relevés page par page, tirés des lignes « BANC-VO » des journaux d'exécution (si le paquet de résultats manque)."""
    for d in sorted(p for p in Path(dossier).iterdir() if p.is_dir()):
        pages = {}
        for journal in sorted(d.glob("instrumentation_log_*.log")):
            for ligne in journal.read_text(encoding="utf-8", errors="replace").splitlines():
                m = re.search(r"BANC-VO\t(\d+)\t(.*)$", ligne)
                if m:
                    pages.setdefault(m.group(1), []).append(m.group(2))
        if pages:
            (d / "releves").mkdir(exist_ok=True)
            for numero, lignes in pages.items():
                (d / "releves" / f"{numero}_voiceover_ios.txt").write_text("\n".join(lignes) + "\n", encoding="utf-8")
        print(f"session {d.name} : {len(pages)} relevé(s) tiré(s) des journaux")


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__ or "usage : voir l'en-tête du fichier")
    commande, args = a[0], a[1:]
    {"envoyer": envoyer, "lancer": lancer, "attendre": lambda f, m="45": attendre(f, int(m)),
     "rapatrier": rapatrier, "releves": releves}[commande](*args)
