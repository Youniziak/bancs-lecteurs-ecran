#!/usr/bin/env python3
# Essai de browserstack.py sans BrowserStack : un faux serveur, sur cette machine, répond comme leur API (envoi des
# fichiers, build, état, détails de session, paquet de résultats, journaux). Il vérifie au passage ce que le script
# envoie : les identifiants, le champ « file », le corps de la build. Le paquet de résultats n'est pas prêt au premier
# appel, puis il est servi par un autre serveur (comme un espace de stockage) : le script doit réessayer, et ne pas y
# envoyer les identifiants (cet autre serveur refuse alors, comme le ferait un vrai). Puis une faute posée exprès : de
# mauvais identifiants doivent arrêter le script, sans écrire le nom d'utilisateur dans le journal.
# Usage : python3 -I essai_browserstack.py  ->  dernière ligne attendue : « essai de browserstack.py : 10 sur 10 »
import base64
import io
import json
import os
import subprocess
import sys
import tempfile
import threading
import zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ICI = Path(__file__).resolve().parent
NOM, CLE = "kevin_essai", "cle-secrete-123"
vu = {"build": None, "fichiers": [], "etats": 0, "paquet": 0, "stockage": []}


def paquet_zip():
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        z.writestr("Test.xcresult/Info.plist", "<plist/>")
    return b.getvalue()


class Faux(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def repondre(self, code, corps, type_corps="application/json"):
        donnees = corps if isinstance(corps, bytes) else json.dumps(corps).encode()
        self.send_response(code)
        self.send_header("Content-Type", type_corps)
        self.send_header("Content-Length", str(len(donnees)))
        self.end_headers()
        self.wfile.write(donnees)

    def autorise(self):
        attendu = "Basic " + base64.b64encode(f"{NOM}:{CLE}".encode()).decode()
        if self.headers.get("Authorization") != attendu:
            self.repondre(401, {"error": f"Authorization required for user {NOM}"})
            return False
        return True

    def do_POST(self):
        if not self.autorise():
            return
        corps = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        if self.path.endswith("/v2/app") or self.path.endswith("/v2/test-suite"):
            ok = b'name="file"; filename="' in corps and self.headers.get("Content-Type", "").startswith("multipart/form-data")
            vu["fichiers"].append(ok)
            if self.path.endswith("/v2/app"):
                return self.repondre(200, {"app_url": "bs://app123"})
            return self.repondre(200, {"test_suite_url": "bs://suite456"})
        if self.path.endswith("/v2/build"):
            vu["build"] = json.loads(corps)
            return self.repondre(200, {"message": "Success", "build_id": "b789"})
        self.repondre(404, {"error": "inconnu"})

    def do_GET(self):
        if self.path.startswith("/stockage/"):
            # un autre serveur (même machine, autre nom) : il refuse une double authentification, comme un vrai
            vu["stockage"].append("Authorization" in self.headers)
            if "Authorization" in self.headers:
                return self.repondre(400, {"error": "Only one auth mechanism allowed"})
            return self.repondre(200, paquet_zip(), "application/zip")
        if not self.autorise():
            return
        hote = f"http://127.0.0.1:{self.server.server_port}"
        if self.path == "/app-automate/xcuitest/v2/builds/b789":
            vu["etats"] += 1
            if vu["etats"] == 1:
                return self.repondre(200, {"id": "b789", "status": "running"})
            return self.repondre(200, {"id": "b789", "status": "done", "duration": 321, "devices": [
                {"device": "iPhone 16", "os_version": "27", "sessions": [{"id": "s1", "status": "passed",
                                                                          "testcases": {"count": 1}}]}]})
        if self.path == "/app-automate/xcuitest/v2/builds/b789/sessions/s1":
            return self.repondre(200, {"id": "s1", "testcases": {"data": [{"class": "LireVoiceOverTests", "testcases": [
                {"name": "testLireLesPages", "status": "passed", "instrumentation_log": hote + "/journaux/inst1",
                 "device_log": hote + "/journaux/app1", "video": hote + "/video/v1"}]}]}})
        if self.path == "/app-automate/xcuitest/v2/builds/b789/sessions/s1/resultbundle":
            vu["paquet"] += 1
            if vu["paquet"] == 1:
                return self.repondre(404, {"message": "Result bundle not available yet"})
            self.send_response(302)
            self.send_header("Location", f"http://localhost:{self.server.server_port}/stockage/rb1?signature=essai")
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        if self.path == "/journaux/inst1":
            return self.repondre(200, "Test Suite started\nBANC-VO\t01\t1\t2026-12-12 06:00:00.000\tChamps obligatoires, Niveau d’en-tête 1\n"
                                      "BANC-VO\t01\t2\t2026-12-12 06:00:01.000\tA, adresse, required, Champ de texte, Requis\n".encode(), "text/plain")
        if self.path == "/journaux/app1":
            return self.repondre(200, b"journal de l'application", "text/plain")
        self.repondre(404, {"error": "inconnu"})


def lancer(env, *args):
    r = subprocess.run([sys.executable, "-I", str(ICI / "browserstack.py"), *args], env=env, capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


def main():
    serveur = ThreadingHTTPServer(("127.0.0.1", 0), Faux)
    threading.Thread(target=serveur.serve_forever, daemon=True).start()
    env = dict(os.environ, BROWSERSTACK_API=f"http://127.0.0.1:{serveur.server_port}", BROWSERSTACK_USERNAME=NOM,
               BROWSERSTACK_ACCESS_KEY=CLE, BROWSERSTACK_PAUSE="0.1")
    bons, controles = 0, []
    with tempfile.TemporaryDirectory(prefix="essai_bs_") as d:
        d = Path(d)
        (d / "a.ipa").write_bytes(b"ipa")
        (d / "t.zip").write_bytes(b"zip")
        etat = str(d / "etat.json")
        c, out = lancer(env, "envoyer", str(d / "a.ipa"), str(d / "t.zip"), etat)
        controles.append(("envoi des deux fichiers, champ « file »", c == 0 and vu["fichiers"] == [True, True] and "test envoyé : bs://suite456" in out))
        c, out = lancer(env, "lancer", etat, "iPhone 16-27", "oui", "fr", "fr_FR")
        b = vu["build"] or {}
        controles.append(("corps de la build", c == 0 and b.get("app") == "bs://app123" and b.get("testSuite") == "bs://suite456"
                          and b.get("devices") == ["iPhone 16-27"] and b.get("local") is True and b.get("enableResultBundle") is True
                          and b.get("language") == "fr" and b.get("locale") == "fr_FR"))
        c, out = lancer(env, "attendre", etat, "1")
        controles.append(("attente jusqu'à « done »", c == 0 and "build : running" in out and "build finie : done" in out))
        e = json.loads(Path(etat).read_text())
        controles.append(("session trouvée", e.get("sessions") == ["s1"]))
        c, out = lancer(env, "rapatrier", etat, str(d / "bs"))
        controles.append(("paquet de résultats décompressé, au deuxième essai", c == 0 and vu["paquet"] == 2
                          and (d / "bs/s1/resultbundle/Test.xcresult/Info.plist").exists()))
        controles.append(("identifiants pas envoyés à l'autre serveur", vu["stockage"] == [False]))
        controles.append(("journaux rapatriés, sans la vidéo", (d / "bs/s1/instrumentation_log_1.log").exists()
                          and (d / "bs/s1/device_log_2.log").exists() and not list((d / "bs/s1").glob("video*"))))
        c, out = lancer(env, "releves", str(d / "bs"))
        rel = d / "bs/s1/releves/01_voiceover_ios.txt"
        controles.append(("relevé tiré des lignes BANC-VO", c == 0 and rel.exists()
                          and rel.read_text().splitlines()[1].endswith("A, adresse, required, Champ de texte, Requis")))
        # faute posée exprès : de mauvais identifiants
        c, out = lancer(dict(env, BROWSERSTACK_ACCESS_KEY="mauvaise"), "lancer", etat, "iPhone 16-27", "non")
        controles.append(("mauvais identifiants : arrêt, HTTP 401", c != 0 and "HTTP 401" in out))
        controles.append(("le nom d'utilisateur n'est pas écrit", NOM not in out and "***" in out))
    serveur.shutdown()
    for nom, ok in controles:
        bons += ok
        print(f"{'ok ' if ok else 'RATÉ'} {nom}")
    print(f"essai de browserstack.py : {bons} sur {len(controles)}")
    sys.exit(0 if bons == len(controles) else 1)


if __name__ == "__main__":
    main()
