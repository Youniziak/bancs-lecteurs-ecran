# Banc Firefox, premier essai : le « Zoom texte seulement » d'un vrai Firefox, sur une page à nous (aucune visite).
# Usage : python -I zoom_texte.py <firefox.exe> <geckodriver.exe ou vide> <dossier de sortie>
# Trois cas, qui doivent se distinguer :
#  - sans zoom : la mesure de départ ;
#  - texte seul, six crans (comme Ctrl et Plus six fois) : le texte double, le bloc coloré ne change pas, et le ratio
#    de pixels non plus ;
#  - page entière, six crans : le contrôle. Tout grandit, et le ratio de pixels double. Si l'essai ne voit pas la
#    différence entre ce cas et le précédent, il est aveugle.
# Deux façons de zoomer, dans cet ordre : FullZoom.enlarge(), la fonction que Firefox appelle pour Ctrl et Plus ; si
# Firefox la refuse, de vraies touches Ctrl et Plus (pavé numérique), envoyées à la fenêtre de Firefox par Windows.
import ctypes
import json
import os
import pathlib
import re
import subprocess
import sys
import time

from selenium import webdriver
from selenium.common.exceptions import WebDriverException
from selenium.webdriver.firefox.options import Options
from selenium.webdriver.firefox.service import Service

firefox, gecko, sortie = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(sortie, exist_ok=True)
page = pathlib.Path(sortie, "page_essai.html").resolve()
page.write_text(
    '<!doctype html><html lang="fr"><meta charset="utf-8"><title>Essai</title>'
    '<body style="margin:0"><p id="t" style="font-size:16px;margin:8px">Texte d\'essai</p>'
    '<div id="b" style="width:200px;height:100px;background:#36c"></div></body></html>',
    encoding="utf-8")


def version_firefox():
    ini = pathlib.Path(firefox).with_name("application.ini")
    if ini.exists():
        m = re.search(r"^Version=(\d+)", ini.read_text(encoding="utf-8", errors="replace"), re.M)
        if m:
            return int(m.group(1))
    m = re.search(r"(\d+)\.", subprocess.run([firefox, "--version"], capture_output=True, text=True).stdout)
    return int(m.group(1)) if m else 0


def version_gecko():
    if not gecko or not os.path.exists(gecko):
        return (0, 0)
    m = re.search(r"geckodriver (\d+)\.(\d+)", subprocess.run([gecko, "--version"], capture_output=True, text=True).stdout)
    return (int(m.group(1)), int(m.group(2))) if m else (0, 0)


vf, vg = version_firefox(), version_gecko()
print(f"Firefox {vf}, geckodriver {vg[0]}.{vg[1]}")


def zoom_fonction(d, crans):
    with d.context(d.CONTEXT_CHROME):
        return d.execute_script(f"for (let i = 0; i < {crans}; i++) FullZoom.enlarge(); return ZoomManager.zoom;")


def zoom_touches(crans):
    u = ctypes.windll.user32
    fenetre = u.FindWindowW("MozillaWindowClass", None)
    if fenetre:
        u.SetForegroundWindow(fenetre)
    time.sleep(0.5)
    for _ in range(crans):
        u.keybd_event(0x11, 0, 0, 0)        # Ctrl enfoncé
        u.keybd_event(0x6B, 0, 0, 0)        # Plus du pavé numérique
        u.keybd_event(0x6B, 0, 2, 0)
        u.keybd_event(0x11, 0, 2, 0)        # Ctrl relâché
        time.sleep(0.4)
    return None


def lancer(nom, plein, acces):
    # acces : demander l'accès à la fonction de zoom de Firefox (Firefox 138 et plus, geckodriver 0.36 et plus)
    o = Options()
    o.binary_location = firefox
    if acces and vf >= 138:
        o.add_argument("-remote-allow-system-access")
    o.set_preference("browser.zoom.full", plein)
    args = ["--allow-system-access"] if acces and vg >= (0, 36) else []
    service = Service(gecko or None, service_args=args, log_output=os.path.join(sortie, f"geckodriver_{nom}.log"))
    return webdriver.Firefox(options=o, service=service)


def essai(nom, plein, crans):
    try:
        d = lancer(nom, plein, True)
    except WebDriverException as e:
        print(f"  {nom} : démarrage refusé avec l'accès demandé ({str(e).splitlines()[0][:120]}), essai sans")
        d = lancer(nom, plein, False)
    try:
        d.set_window_size(1280, 900)
        d.get(page.as_uri())
        zoom, methode = None, "aucune"
        if crans:
            try:
                zoom, methode = zoom_fonction(d, crans), "fonction de Firefox"
            except WebDriverException as e:
                print(f"  {nom} : fonction de Firefox refusée ({str(e).splitlines()[0][:120]}), essai avec les touches")
                zoom, methode = zoom_touches(crans), "touches Ctrl et Plus"
            time.sleep(1)
        r = d.execute_script(
            "const t = document.getElementById('t'), b = document.getElementById('b').getBoundingClientRect();"
            "return {ratio: window.devicePixelRatio, police: getComputedStyle(t).fontSize,"
            " hauteur_texte: t.getBoundingClientRect().height, bloc: [b.width, b.height], largeur_vue: window.innerWidth};")
        d.save_screenshot(os.path.join(sortie, f"{nom}.png"))
        r.update(nom=nom, zoom=zoom, methode=methode)
        print(json.dumps(r, ensure_ascii=False))
        return r
    finally:
        d.quit()


a = essai("sans_zoom", True, 0)
t = essai("texte_seul_200", False, 6)
p = essai("page_entiere_200", True, 6)
cas = [
    ("texte seul : le texte au moins 1,8 fois plus haut, le bloc et le ratio de pixels inchangés",
     t["hauteur_texte"] >= 1.8 * a["hauteur_texte"] and t["bloc"] == a["bloc"] and t["ratio"] == a["ratio"]),
    ("page entière (le contrôle) : le ratio de pixels doublé",
     abs(p["ratio"] - 2 * a["ratio"]) < 0.01),
    ("les deux zooms se distinguent : le ratio change avec la page entière, pas avec le texte seul",
     t["ratio"] != p["ratio"]),
]
for nom, ok in cas:
    print(f"  {'ok ' if ok else '⚠ '} {nom}")
bons = sum(ok for _, ok in cas)
with open(os.path.join(sortie, "resume.json"), "w", encoding="utf-8") as f:
    json.dump({"firefox": vf, "geckodriver": list(vg), "mesures": [a, t, p],
               "verdicts": [{"cas": n, "ok": ok} for n, ok in cas]}, f, ensure_ascii=False, indent=1)
print(f"{bons} essai(s) sur {len(cas)} comme attendu")
sys.exit(0 if bons == len(cas) else 1)
