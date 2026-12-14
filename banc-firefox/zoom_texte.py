# Banc Firefox, premier essai : le « Zoom texte seulement » d'un vrai Firefox, sur une page à nous (aucune visite).
# Usage : python -I zoom_texte.py <firefox.exe> <geckodriver.exe ou vide> <dossier de sortie>
# Trois cas, qui doivent se distinguer :
#  - sans zoom : la mesure de départ ;
#  - texte seul, jusqu'à 200 % (comme Ctrl et Plus jusqu'à 200 %) : la police double, le bloc coloré ne change pas, et
#    le ratio de pixels non plus ;
#  - page entière, jusqu'à 200 % : le contrôle. Tout grandit, et le ratio de pixels double. Si l'essai ne voit pas la
#    différence entre ce cas et le précédent, il est aveugle.
# Deux façons de zoomer, dans cet ordre : FullZoom.enlarge(), la fonction que Firefox appelle pour Ctrl et Plus (elle
# demande que Firefox démarre avec MOZ_REMOTE_ALLOW_SYSTEM_ACCESS=1) ; si Firefox la refuse, de vraies touches Ctrl et
# Plus (pavé numérique), envoyées à la fenêtre de Firefox par Windows, jusqu'à ce que la mesure atteigne 200 %.
# On compte les crans : combien d'appuis sur Ctrl et Plus il faut pour arriver à 200 %.
# Version 2 (14 décembre) : la version 1 passait l'accès par les « capabilities », ce que Firefox 161 refuse, et ne
# zoomait que de six crans ; avec les touches, six crans ont donné 160 % environ.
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

sys.stdout.reconfigure(encoding="utf-8", errors="replace")      # la console de Windows n'est pas en UTF-8
os.environ["MOZ_REMOTE_ALLOW_SYSTEM_ACCESS"] = "1"              # transmis à geckodriver, puis à Firefox

firefox, gecko, sortie = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(sortie, exist_ok=True)
page = pathlib.Path(sortie, "page_essai.html").resolve()
page.write_text(
    '<!doctype html><html lang="fr"><meta charset="utf-8"><title>Essai</title>'
    '<body style="margin:0"><p id="t" style="font-size:16px;margin:8px">Texte d\'essai</p>'
    '<div id="b" style="width:200px;height:100px;background:#36c"></div></body></html>',
    encoding="utf-8")
MESURE = ("const t = document.getElementById('t'), b = document.getElementById('b').getBoundingClientRect();"
          "return {ratio: window.devicePixelRatio, police: parseFloat(getComputedStyle(t).fontSize),"
          " hauteur_texte: t.getBoundingClientRect().height, bloc: [b.width, b.height], largeur_vue: window.innerWidth};")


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


def lancer(nom, plein, acces):
    o = Options()
    o.binary_location = firefox
    o.set_preference("browser.zoom.full", plein)
    args = ["--allow-system-access"] if acces and vg >= (0, 36) else []
    service = Service(gecko or None, service_args=args, log_output=os.path.join(sortie, f"geckodriver_{nom}.log"))
    return webdriver.Firefox(options=o, service=service)


def zoom_fonction(d):
    # comme Ctrl et Plus, jusqu'à 200 % ; rend le zoom atteint, le nombre de crans et la liste des crans de Firefox
    with d.context(d.CONTEXT_CHROME):
        return d.execute_script(
            "let n = 0; while (ZoomManager.zoom < 2 && n < 20) { FullZoom.enlarge(); n++; }"
            "return [ZoomManager.zoom, n, Services.prefs.getCharPref('toolkit.zoomManager.zoomValues', '')];")


def zoom_touches(d, atteint):
    # de vraies touches Ctrl et Plus, une à une, jusqu'à ce que la mesure dise 200 % ; rend le nombre de crans
    u = ctypes.windll.user32
    fenetre = u.FindWindowW("MozillaWindowClass", None)
    if fenetre:
        u.SetForegroundWindow(fenetre)
    time.sleep(0.5)
    for n in range(1, 16):
        u.keybd_event(0x11, 0, 0, 0)        # Ctrl enfoncé
        u.keybd_event(0x6B, 0, 0, 0)        # Plus du pavé numérique
        u.keybd_event(0x6B, 0, 2, 0)
        u.keybd_event(0x11, 0, 2, 0)        # Ctrl relâché
        time.sleep(0.6)
        if atteint(d.execute_script(MESURE)):
            return n
    return None


def essai(nom, plein, zoomer, atteint=None):
    try:
        d = lancer(nom, plein, True)
    except WebDriverException as e:
        print(f"  {nom} : démarrage refusé avec l'accès demandé ({str(e).splitlines()[0][:120]}), essai sans")
        d = lancer(nom, plein, False)
    try:
        d.set_window_size(1280, 900)
        d.get(page.as_uri())
        r = {"zoom": None, "crans": 0, "crans_de_firefox": None, "methode": "aucune"}
        if zoomer:
            try:
                z, n, liste = zoom_fonction(d)
                r.update(zoom=z, crans=n, crans_de_firefox=liste, methode="fonction de Firefox")
            except WebDriverException as e:
                print(f"  {nom} : fonction de Firefox refusée ({str(e).splitlines()[0][:120]}), essai avec les touches")
                r.update(crans=zoom_touches(d, atteint), methode="touches Ctrl et Plus")
            time.sleep(1)
        r.update(d.execute_script(MESURE))
        d.save_screenshot(os.path.join(sortie, f"{nom}.png"))
        r["nom"] = nom
        print(json.dumps(r, ensure_ascii=False))
        return r
    finally:
        d.quit()


a = essai("sans_zoom", True, False)
t = essai("texte_seul_200", False, True, lambda m: m["police"] >= 2 * a["police"] - 0.01)
p = essai("page_entiere_200", True, True, lambda m: m["ratio"] >= 2 * a["ratio"] - 0.01)
cas = [
    ("texte seul : la police exactement doublée, le bloc et le ratio de pixels inchangés",
     abs(t["police"] - 2 * a["police"]) < 0.01 and t["bloc"] == a["bloc"] and t["ratio"] == a["ratio"]),
    ("page entière (le contrôle) : le ratio de pixels doublé, la police inchangée",
     abs(p["ratio"] - 2 * a["ratio"]) < 0.01 and p["police"] == a["police"]),
    ("les deux zooms se distinguent : le ratio change avec la page entière, pas avec le texte seul",
     t["ratio"] != p["ratio"]),
]
for nom, ok in cas:
    print(f"  {'ok ' if ok else '⚠ '} {nom}")
print(f"crans pour arriver à 200 % : texte seul {t['crans']}, page entière {p['crans']}"
      + (f" ; crans de Firefox : {t['crans_de_firefox']}" if t["crans_de_firefox"] else ""))
bons = sum(ok for _, ok in cas)
with open(os.path.join(sortie, "resume.json"), "w", encoding="utf-8") as f:
    json.dump({"firefox": vf, "geckodriver": list(vg), "mesures": [a, t, p],
               "verdicts": [{"cas": n, "ok": ok} for n, ok in cas]}, f, ensure_ascii=False, indent=1)
print(f"{bons} essai(s) sur {len(cas)} comme attendu")
sys.exit(0 if bons == len(cas) else 1)
