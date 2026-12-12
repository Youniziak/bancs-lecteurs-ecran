#!/bin/bash
# Banc TalkBack, dans l'émulateur des machines de GitHub.
# Installe TalkBack et eSpeak NG, ouvre la démo dans Chrome, allume TalkBack, le fait parcourir la page,
# et garde tout ce qu'il dit (journal TBSPEAK), des captures d'écran et le journal complet d'Android.
set -u
cd "$(dirname "$0")"
OUT=sortie; mkdir -p "$OUT"
DEMO="${DEMO:-http://10.0.2.2:8000/fautes.html}"
# Pour un site en ligne : DEMO=https://…, GESTES=nombre d'éléments à parcourir ; ATTENTE_FIN = secondes d'écoute
# à la fin (0 par défaut).
GESTES="${GESTES:-40}"; ATTENTE_FIN="${ATTENTE_FIN:-0}"
# Plusieurs pages : LISTE = fichier avec une adresse par ligne ; la machine LOT
# (0, 1, …) sur LOTS lit une page sur LOTS ; FIN = expression (grep -E) de la phrase où s'arrêter (début du pied de
# page) ; ATTENTE_GESTE = secondes entre deux gestes (3 pour la démo ; la phrase est relevée dès que TalkBack la demande).
LISTE="${LISTE:-}"; LOT="${LOT:-0}"; LOTS="${LOTS:-1}"; FIN="${FIN:-}"; ATTENTE_GESTE="${ATTENTE_GESTE:-3}"
PAGES=(); NOMS=()
if [ -n "$LISTE" ]; then
  mapfile -t TOUTES < <(grep -v -E '^[[:space:]]*(#|$)' "$LISTE")
  for i in "${!TOUTES[@]}"; do
    [ $((i % LOTS)) -eq "$LOT" ] || continue
    u="${TOUTES[$i]}"; c="${u#*://*/}"; [ "$c" = "$u" ] && c=""; c="${c%/}"; [ -z "$c" ] && c=accueil
    PAGES+=("$u"); NOMS+=("$(printf %02d $((i + 1)))_$(printf '%s' "$c" | sed -E 's/[^A-Za-z0-9-]+/_/g')")
  done
  DEMO="${PAGES[0]}"
  echo "Pages de cette machine (lot $LOT sur $LOTS) : ${#PAGES[@]}"
fi
TB=com.android.talkback/com.google.android.marvin.talkback.TalkBackService
n=0
etape(){ echo "== $(date +%T) $*"; adb shell log -t TBSPEAK "=== $* ===" >/dev/null 2>&1; }
capture(){ n=$((n+1)); adb exec-out screencap -p > "$OUT/ecran_$(printf %02d $n)_$1.png" 2>/dev/null; }
attendre(){ sleep "${1:-3}"; }
# Un geste de TalkBack, par le récepteur ajouté au banc (même chemin qu'un vrai geste reconnu sur l'écran)
geste(){ adb shell am broadcast -a fr.exylia.banc.GESTE --ei id "$1" >/dev/null 2>&1; }
SUIVANT=4; PRECEDENT=3; ACTIVER=17
# La dernière phrase utile : on saute les marques du banc et les conseils de TalkBack (« Double-tap to activate »)
derniere_phrase(){ adb logcat -d -s TBSPEAK:I 2>/dev/null | sed -E 's/^.*TBSPEAK *: ?//' | grep -v -E '^(===|Double-tap|$)' | tail -1; }
phrase_recente(){ tail -n 40 "$OUT/tbspeak.log" | sed -E 's/^.*TBSPEAK *\( *[0-9]+\): ?//' | grep -v -E '^(===|Double-tap|$)' | tail -1; }
# La fenêtre des cookies du site d'Okeenea est refusée avant d'allumer TalkBack (« Non merci », par l'arbre que voit
# UI Automator), une seule fois : elle a été lue à part, sur la page d'accueil, et le choix est gardé par Chrome.
refuser_cookies(){
  # Au premier essai (exécution 48597384507), la fenêtre de Chrome « Chrome notifications make things easier »
  # couvrait la page : on la ferme d'abord (« No thanks »), puis on cherche « Non merci ».
  for essai in 1 2 3 4 5; do
    adb shell uiautomator dump /sdcard/ui.xml >/dev/null 2>&1
    adb pull /sdcard/ui.xml "$OUT/ui_cookies_$essai.xml" >/dev/null 2>&1
    b=$(python3 - "$OUT/ui_cookies_$essai.xml" <<'PY'
import re, sys
try:
    s = open(sys.argv[1], encoding='utf-8', errors='replace').read()
except OSError:
    sys.exit()
noeuds = []
for m in re.finditer(r'<node [^>]*>', s):
    n = m.group(0)
    t = re.search(r' text="([^"]*)"', n)
    d = re.search(r' content-desc="([^"]*)"', n)
    b = re.search(r'bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', n)
    if b:
        noeuds.append(((t.group(1) if t else '') + ' ' + (d.group(1) if d else ''), tuple(map(int, b.groups()))))
for genre, motif in (('cookies', r'non merci'), ('chrome', r'^\s*no thanks\s*$')):
    for texte, (x1, y1, x2, y2) in noeuds:
        if re.search(motif, texte.strip(), re.I):
            print(genre, (x1 + x2) // 2, (y1 + y2) // 2)
            sys.exit()
PY
)
    set -- $b
    case "${1:-}" in
      cookies) adb shell input tap "$2" "$3"; etape "fenêtre des cookies refusée (Non merci, $2 $3)"; attendre 3; return 0;;
      chrome) adb shell input tap "$2" "$3"; etape "fenêtre de Chrome fermée (No thanks)"; attendre 4;;
      *) attendre 5;;
    esac
  done
  etape "fenêtre des cookies : pas de bouton « Non merci »"
}

etape "serveur de la démo"
(cd demo && exec python3 -m http.server 8000 --bind 127.0.0.1) >/dev/null 2>&1 &
SRVPID=$!

etape "réglages"
adb shell svc power stayon true
adb shell settings put system screen_off_timeout 2147483647
adb shell input keyevent KEYCODE_WAKEUP
adb shell wm dismiss-keyguard
# Chrome lit ses options en ligne de commande quand il est l'application « en débogage » : pas d'écrans d'accueil
adb shell am set-debug-app --persistent com.android.chrome
adb shell "echo '_ --disable-fre --no-default-browser-check --no-first-run --disable-features=TranslateUI,Translate' > /data/local/tmp/chrome-command-line"

etape "calme : pas de mises à jour, pas de notifications"
# Au premier essai, une mise à jour de Google en arrière-plan a fermé Chrome au milieu du parcours
for p in com.android.vending com.google.android.googlequicksearchbox com.google.android.apps.youtube.music com.google.android.youtube com.google.android.gm com.google.android.apps.photos; do
  adb shell pm disable-user --user 0 $p >/dev/null 2>&1
done
adb shell settings put global package_verifier_user_consent -1 >/dev/null 2>&1
adb shell cmd notification set_dnd priority >/dev/null 2>&1

etape "installation"
adb install -r -g ../talkback.apk | tail -1
adb install -r ../espeak.apk | tail -1
adb shell settings put secure tts_default_synth com.reecedunn.espeak
adb shell am start -W -a android.speech.tts.engine.INSTALL_TTS_DATA -p com.reecedunn.espeak >/dev/null
attendre 15
adb shell input keyevent KEYCODE_HOME

etape "journal de la parole"
adb logcat -c
adb logcat -v time -s TBSPEAK:I > "$OUT/tbspeak.log" 2>&1 &
LOGPID=$!

etape "démo ouverte dans Chrome"
adb shell am start -W -a android.intent.action.VIEW -d "$DEMO" com.android.chrome >/dev/null
attendre 20
capture demo_sans_talkback
[ -n "$LISTE" ] && refuser_cookies

etape "TalkBack allumé"
adb shell settings put secure enabled_accessibility_services "$TB"
adb shell settings put secure accessibility_enabled 1
for i in $(seq 1 30); do adb shell dumpsys accessibility | grep -q "touchExplorationEnabled=true" && break; sleep 2; done
attendre 10
# Le tutoriel de TalkBack peut s'ouvrir : on revient sur la démo
adb shell input keyevent KEYCODE_BACK
attendre 3
adb shell am start -a android.intent.action.VIEW -d "$DEMO" com.android.chrome >/dev/null
attendre 15
capture talkback_allume

if [ -n "$LISTE" ]; then
  for k in "${!PAGES[@]}"; do
    u="${PAGES[$k]}"; nom="${NOMS[$k]}"
    etape "page $nom : $u"
    # même onglet pour toutes les pages (identifiant d'application du banc)
    adb shell am start -W -a android.intent.action.VIEW -d "$u" --es com.android.browser.application_id fr.exylia.banc com.android.chrome >/dev/null
    attendre 15
    capture "${nom}_debut"
    avant=""; pareil=0
    for i in $(seq 1 "$GESTES"); do
      geste $SUIVANT; sleep "$ATTENTE_GESTE"
      p=$(phrase_recente)
      if [ -n "$FIN" ] && printf '%s\n' "$p" | grep -q -E "$FIN"; then etape "arrêt du banc : début du pied de page"; break; fi
      # Bout de la page : TalkBack n'a plus d'élément. Sans arrêt, il passe à la barre de Chrome et relit la page jusqu'au
      # dernier geste (exécution 49003027976 : pages d'essai relues une douzaine de fois, 200 gestes, 40 minutes).
      # Pas dans les 3 premiers gestes : si TalkBack partait du bas de la page, le geste suivant le ramène en haut.
      case "$p" in "No next"*) if [ "$i" -gt 3 ]; then etape "arrêt du banc : TalkBack dit « No next », bout de la page"; break; fi;; esac
      if [ "$p" = "$avant" ]; then pareil=$((pareil + 1)); else pareil=0; fi; avant="$p"
      if [ "$pareil" -ge 4 ]; then etape "arrêt du banc : la même phrase revient, bout de la page"; break; fi
      [ $((i % 40)) -eq 0 ] && capture "${nom}_element_$i"
    done
    etape "fin de la page $nom"
  done
  ATTENTE_FIN=0
else
etape "diagnostic : 5 glissés envoyés comme des touchers sur l'écran"
for i in $(seq 1 5); do adb shell input swipe 120 1300 620 1310 90; attendre 2; done

etape "diagnostic : 3 fois Alt + flèche droite"
for i in $(seq 1 3); do adb shell input keycombination KEYCODE_ALT_LEFT KEYCODE_DPAD_RIGHT; attendre 2; done

etape "parcours de la page : élément suivant, $GESTES fois"
for i in $(seq 1 "$GESTES"); do
  geste $SUIVANT; attendre 3
  p=$(derniere_phrase)
  [ $((i % 10)) -eq 0 ] && capture "element_$i"
done
capture apres_parcours
fi

if [ "$ATTENTE_FIN" -gt 0 ]; then
  etape "écoute encore $ATTENTE_FIN s"
  attendre "$ATTENTE_FIN"
  capture fin_ecoute
fi

etape "fin"
attendre 3
adb logcat -d > "$OUT/logcat_complet.txt"
adb shell dumpsys accessibility > "$OUT/accessibilite.txt"
kill $LOGPID $SRVPID 2>/dev/null
sed -E 's/^.*TBSPEAK *\( *[0-9]+\): ?//' "$OUT/tbspeak.log" > "$OUT/ce_que_dit_talkback.txt"
echo "Phrases relevées : $(grep -c . "$OUT/ce_que_dit_talkback.txt")"
if [ -n "$LISTE" ]; then
  awk -v out="$OUT" '/^=== page / { nom = $3; system("mkdir -p \"" out "/" nom "\""); f = out "/" nom "/talkback.txt" } f { print > f }' "$OUT/ce_que_dit_talkback.txt"
  for d in "$OUT"/[0-9]*_*/; do echo "$(basename "$d") : $(grep -v -c -E '^(===|Double-tap|$)' "$d/talkback.txt") phrases"; done
fi
