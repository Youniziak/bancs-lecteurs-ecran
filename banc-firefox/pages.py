# Banc Firefox : des pages d'un site, à taille normale puis avec le « Zoom texte seulement » à 200 %.
# Usage : python -I pages.py <firefox.exe> <geckodriver.exe ou vide> <liste d'adresses> <dossier de sortie>
# Pour chaque page : un seul chargement. Le banc refuse le bandeau de cookies s'il trouve un bouton de refus (le choix
# le plus protecteur), mesure la page, prend une capture de l'écran et une de la page entière, passe le texte seul à
# 200 % (comme Ctrl et Plus jusqu'à 200 %), puis mesure et capture de nouveau.
# Les mesures sont générales : liens, boutons, images, vidéos, titres, champs. Pour chacun : sa place, s'il est caché,
# s'il sort de l'écran, s'il est coupé par un parent qui masque ce qui dépasse, et, dans le premier écran, ce qui est
# dessus. Aucun texte du site n'est écrit dans le journal public : tout va dans le dossier de sortie, chiffré ensuite.
import json
import os
import re
import sys
import time

from selenium import webdriver
from selenium.common.exceptions import WebDriverException
from selenium.webdriver.firefox.options import Options
from selenium.webdriver.firefox.service import Service

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
os.environ["MOZ_REMOTE_ALLOW_SYSTEM_ACCESS"] = "1"
firefox, gecko, liste, sortie = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
os.makedirs(sortie, exist_ok=True)
adresses = [l.strip() for l in open(liste, encoding="utf-8") if l.strip() and not l.startswith("#")]

MESURE = r"""
const W = innerWidth, H = innerHeight, sortie = [];
const sel = 'a, button, [role="button"], [role="link"], img, svg, video, iframe, h1, h2, h3, h4, h5, h6, input, select, textarea, [role="img"]';
const decrire = (e) => e ? e.tagName.toLowerCase() + (e.id ? '#' + e.id : '') +
  (typeof e.className === 'string' && e.className.trim() ? '.' + e.className.trim().split(/\s+/)[0] : '') : null;
for (const el of document.querySelectorAll(sel)) {
  const r = el.getBoundingClientRect();
  if (r.width === 0 && r.height === 0) continue;
  const cs = getComputedStyle(el);
  const nom = (el.getAttribute('aria-label') || el.getAttribute('alt') || el.getAttribute('title') ||
               el.innerText || el.textContent || '').trim().replace(/\s+/g, ' ').slice(0, 160);
  let coupe_par = null;
  for (let p = el.parentElement; p && p !== document.body; p = p.parentElement) {
    const ps = getComputedStyle(p);
    if (/(hidden|clip)/.test(ps.overflowX + ps.overflowY)) {
      const q = p.getBoundingClientRect();
      if (r.right <= q.left + 1 || r.left >= q.right - 1 || r.bottom <= q.top + 1 || r.top >= q.bottom - 1 ||
          r.right > q.right + 1 || r.bottom > q.bottom + 1) { coupe_par = decrire(p); break; }
    }
  }
  let dessus = null;
  const cx = r.left + r.width / 2, cy = r.top + r.height / 2;
  if (cx >= 0 && cy >= 0 && cx < W && cy < H) {
    const e = document.elementFromPoint(cx, cy);
    dessus = !e ? null : (e === el || el.contains(e) || e.contains(el)) ? 'lui-même' : decrire(e);
  }
  sortie.push({balise: el.tagName.toLowerCase(), nom, x: Math.round(r.left), y: Math.round(r.top + scrollY),
    largeur: Math.round(r.width), hauteur: Math.round(r.height), police: parseFloat(cs.fontSize),
    cache: cs.display === 'none' || cs.visibility === 'hidden' || Number(cs.opacity) === 0,
    sort_a_droite: r.right > W + 1, sort_a_gauche: r.left < -1, coupe_par, dessus,
    dans_entete: !!el.closest('header, [role="banner"]'), position: cs.position});
}
return {adresse: location.href, titre: document.title, largeur: W, hauteur: H,
  defilement_horizontal: document.documentElement.scrollWidth > W + 1, elements: sortie};
"""
REFUS = r"""
const motif = /^(tout refuser|refuser tout|refuser|je refuse|continuer sans accepter|non merci)$/i;
for (const b of document.querySelectorAll('button, a, [role="button"]')) {
  const t = (b.innerText || b.textContent || '').trim().replace(/\s+/g, ' ');
  const r = b.getBoundingClientRect();
  if (motif.test(t) && r.width > 0 && r.height > 0) { b.click(); return true; }
}
return false;
"""


def lancer():
    o = Options()
    o.binary_location = firefox
    o.set_preference("browser.zoom.full", False)      # le zoom ne touche que le texte
    try:
        return webdriver.Firefox(options=o, service=Service(gecko or None, service_args=["--allow-system-access"],
                                                            log_output=os.path.join(sortie, "geckodriver.log")))
    except WebDriverException:
        return webdriver.Firefox(options=o, service=Service(gecko or None,
                                                            log_output=os.path.join(sortie, "geckodriver.log")))


def capturer(d, prefixe):
    d.execute_script("window.scrollTo(0, 0)")
    time.sleep(0.5)
    d.save_screenshot(prefixe + "_ecran.png")
    try:
        d.get_full_page_screenshot_as_file(prefixe + "_page.png")
    except WebDriverException as e:
        print(f"    capture de la page entière impossible : {str(e).splitlines()[0][:100]}")


bilan = []
for n, adresse in enumerate(adresses, 1):
    print(f"page {n} sur {len(adresses)}")
    d = lancer()
    try:
        d.set_window_size(1280, 900)
        d.get(adresse)
        time.sleep(4)
        refus = d.execute_script(REFUS)
        time.sleep(1.5 if refus else 0)
        prefixe = os.path.join(sortie, f"{n:02d}")
        normal = d.execute_script(MESURE)
        capturer(d, prefixe + "_normal")
        with d.context(d.CONTEXT_CHROME):
            zoom, crans = d.execute_script(
                "let n = 0; while (ZoomManager.zoom < 2 && n < 20) { FullZoom.enlarge(); n++; } return [ZoomManager.zoom, n];")
        time.sleep(2)
        agrandi = d.execute_script(MESURE)
        capturer(d, prefixe + "_texte200")
        with open(prefixe + "_mesures.json", "w", encoding="utf-8") as f:
            json.dump({"adresse": adresse, "bandeau_refuse": refus, "zoom": zoom, "crans": crans,
                       "normal": normal, "texte_200": agrandi}, f, ensure_ascii=False, indent=1)
        print(f"  mesurée : {len(normal['elements'])} éléments à taille normale, {len(agrandi['elements'])} à 200 % "
              f"(zoom {zoom}, {crans} crans), bandeau de cookies refusé : {'oui' if refus else 'non trouvé'}")
        bilan.append(True)
    except Exception as e:
        print(f"  erreur du banc : {type(e).__name__}")
        with open(os.path.join(sortie, f"{n:02d}_erreur.txt"), "w", encoding="utf-8") as f:
            f.write(repr(e))
        bilan.append(False)
    finally:
        d.quit()
print(f"{sum(bilan)} page(s) sur {len(adresses)} mesurées")
sys.exit(0 if all(bilan) else 1)
