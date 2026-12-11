#!/bin/bash
# Fait lire les pages par VoiceOver sur l'iPhone simulé, une page par essai, et refait l'essai tant que la page n'est
# pas lue : l'iPhone simulé est redémarré avant chaque nouvel essai.
#
# Pourquoi : l'outil d'Apple (XCUIVoiceOverService) rate souvent, au hasard : VoiceOver ne répond plus au banc, ou
# Safari ne se lance pas (11 décembre 2026 : environ une page sur trois lue du premier coup). Quand un essai marche, il
# lit la page en entier. Le projet vofocus signale que seul un redémarrage de l'iPhone simulé répare VoiceOver muet.
#
# Usage, dans banc-voiceover-ios/ : ./lire_pages.sh <identifiant de l'iPhone simulé> <adresses séparées par « | », ou
# un fichier de liste, une adresse par ligne, « # » pour un commentaire> [pas]
# Variables : ESSAIS (6 par défaut), essais au plus par page ; LOT et LOTS : la machine LOT (de 0 à LOTS-1) lit une page
# sur LOTS, les pages se gardent leur numéro dans la liste ; FIN, l'expression du début du pied de page (arrêt de la
# lecture) ; MONTRER=1 pour montrer dans le journal public ce que dit VoiceOver (pages d'essai du banc seulement).
# Sortie, dans sortie/ : construction.log ; xcodebuild_NN_E.log et Test_NN_E.xcresult pour la page NN, essai E ;
# retenus.txt, une ligne par page (numéro, essai gardé ou « aucun », adresse) ; journal_voiceover.ndjson, le journal de
# VoiceOver (processus « vot ») : ses demandes de parole donnent la phrase entière des phrases coupées, rôle compris,
# et les éléments où il se place leur texte entier (completer.py).
# Ce que la sortie standard doit montrer à la fin : « pages lues : X sur Y ».
set -u
UDID="$1"
ADRESSES="$2"
PAS="${3:-60}"
ESSAIS="${ESSAIS:-6}"
ICI="$(cd "$(dirname "$0")" && pwd)"
MONTRER="${MONTRER:-0}"
LOT="${LOT:-0}"
LOTS="${LOTS:-1}"
FIN="${FIN:-}"
TEMP="${RUNNER_TEMP:-/tmp}"
mkdir -p sortie
: > sortie/retenus.txt

# Le journal de VoiceOver : les éléments où il se place (VOTElement, VOTWebPageMovement) et ses demandes de parole
# (VOTCommon, « OutputRequest »), qui donnent la phrase entière, avec ses mots à lui (« Niveau d’en-tête 2 ») : trouvé
# le 11 décembre avec JOURNAL_LARGE=1 (exécution 48822990908). JOURNAL_LARGE=1 garde tout le journal de VoiceOver et
# celui des processus de la voix de synthèse, pour un essai : beaucoup plus gros (109 Mo pour trois pages d'essai).
ecouter() {
  if [ "${JOURNAL_LARGE:-0}" = "1" ]; then
    FILTRE='process == "vot" OR process CONTAINS[c] "speech" OR process CONTAINS[c] "tts" OR subsystem CONTAINS[c] "speech" OR subsystem CONTAINS[c] "TextToSpeech"'
  else
    FILTRE='process == "vot" AND (category == "VOTElement" OR category == "VOTWebPageMovement" OR (category == "VOTCommon" AND eventMessage CONTAINS "OutputRequest"))'
  fi
  xcrun simctl spawn "$UDID" log stream --level debug --style ndjson --predicate "$FILTRE" \
    >> sortie/journal_voiceover.ndjson 2>&1 &
  JOURNAL=$!
}

arreter_ecoute() {
  kill "$JOURNAL" 2>/dev/null || true
}

# Le redémarrage refait les conditions du premier essai : l'iPhone simulé démarre avec VoiceOver éteint dans ses
# réglages, puis le réglage est allumé, et c'est le test qui fait démarrer VoiceOver par l'outil d'Apple.
# Pourquoi (11 décembre, exécutions 48797542545 et 48799400616) : un premier essai sans redémarrage n'a jamais montré
# le défaut, mais 6 lectures sur 9 faites après un redémarrage l'ont montré : VoiceOver répète le texte de chaque
# élément (« NOTRE SOCIÉTÉ NOTRE SOCIÉTÉ ») et perd le niveau des titres (« En-tête » seul, ou le premier nombre du
# titre pris pour son niveau : « 7. Prenez des photos Niveau d’en-tête 7 »). Piste : avec le réglage allumé, VoiceOver
# démarre de lui-même avec l'iPhone simulé, avant le test. Ce n'est pas vérifié.
redemarrer() {
  arreter_ecoute
  xcrun simctl spawn "$UDID" defaults write com.apple.Accessibility VoiceOverTouchEnabled -bool false || true
  xcrun simctl shutdown "$UDID" || true
  xcrun simctl boot "$UDID"
  xcrun simctl bootstatus "$UDID" -b > /dev/null
  echo "=== $(date -u +%T) après le redémarrage, avant le réglage : $(xcrun simctl spawn "$UDID" launchctl list | grep -i -c voiceover) service(s) VoiceOver" >> sortie/processus_redemarrage.txt
  xcrun simctl spawn "$UDID" launchctl list | grep -i -E 'voiceover|vot' >> sortie/processus_redemarrage.txt || true
  xcrun simctl spawn "$UDID" defaults write com.apple.Accessibility VoiceOverTouchEnabled -bool true || true
  ecouter
}

# La page NN a-t-elle été lue d'après ce journal de xcodebuild ? Page affichée, VoiceOver a répondu, au moins trois
# lignes lues, et la lecture s'est arrêtée pour une bonne raison : la barre de Safari (fin de la page), le début du pied
# de page, ou le nombre de balayages prévu. Une lecture arrêtée par la même phrase qui revient (VoiceOver coincé) ou par
# des erreurs n'est pas une page lue, ni une lecture partie d'ailleurs que du haut de la page.
lue() {
  local num="$1" log="$2" t="$TEMP/lignes_$1"
  awk -F'\t' -v n="$num" '$1 == "BANC-VO" && $2 == n' "$log" > "$t"
  grep -q "page affichée : true" "$t" || return 1
  if grep -q "=== VoiceOver ne répond pas ===" "$t"; then return 1; fi
  if grep -q "haut de la page pas trouvé" "$t"; then return 1; fi
  grep -q -E "VoiceOver passe à la barre de Safari|début du pied de page|balayages, le nombre prévu" "$t" || return 1
  # VoiceOver dans l'état « répétitions » (11 décembre : il répète les textes et perd le niveau des titres, sur des
  # premiers essais comme après un redémarrage) : la page n'est pas comptée comme lue (etat_voiceover.py). Les phrases
  # coupées sont lues en entier dans les demandes de parole du journal : une répétition ne se cache plus derrière la
  # coupure. Deux secondes d'attente, pour que les dernières lignes du journal soient écrites.
  sleep 2
  local etat
  etat="$(python3 -I "$ICI/etat_voiceover.py" "$t" sortie/journal_voiceover.ndjson)"
  echo "page $1 : $(echo "$etat" | tail -1)"
  if [ "$(echo "$etat" | head -1)" = "répétitions" ]; then
    echo "page $1 : VoiceOver dans l'état « répétitions »"
    return 1
  fi
  [ "$(awk -F'\t' '$3 ~ /^[0-9]+$/' "$t" | wc -l)" -ge 3 ]
}

echo "construction du test"
if ! xcodebuild build-for-testing -project BancVO.xcodeproj -scheme BancVO -destination "id=$UDID" \
     -derivedDataPath construction CODE_SIGN_IDENTITY=- > sortie/construction.log 2>&1; then
  grep -E "error:" sortie/construction.log | head -40
  exit 1
fi

ecouter
# Une liste en fichier devient une ligne d'adresses séparées par « | ». Le script tourne avec le bash de macOS (3.2) :
# pas de mapfile (exécution 48797577239 : « mapfile: command not found »).
if [ -f "$ADRESSES" ]; then
  ADRESSES=$(sed -e 's/^[[:space:]]*//' -e 's/[[:space:]]*$//' "$ADRESSES" | grep -v -e '^#' -e '^$' | paste -s -d '|' -)
fi
[ -n "$ADRESSES" ] || { echo "aucune page à lire"; exit 1; }
IFS='|' read -r -a PAGES <<< "$ADRESSES"
i=0
n=0
lues=0
for page in "${PAGES[@]}"; do
  i=$((i + 1))
  [ $(((i - 1) % LOTS)) -eq "$LOT" ] || continue
  n=$((n + 1))
  num=$(printf '%02d' "$i")
  garde="aucun"
  for essai in $(seq 1 "$ESSAIS"); do
    if [ "$n" -gt 1 ] || [ "$essai" -gt 1 ]; then
      redemarrer
    fi
    TEST_RUNNER_ADRESSES="$page" TEST_RUNNER_NUMERO="$i" TEST_RUNNER_PAS="$PAS" TEST_RUNNER_FIN="$FIN" \
      xcodebuild test-without-building -project BancVO.xcodeproj -scheme BancVO -destination "id=$UDID" \
      -derivedDataPath construction -resultBundlePath "sortie/Test_${num}_${essai}.xcresult" \
      > "sortie/xcodebuild_${num}_${essai}.log" 2>&1
    if lue "$num" "sortie/xcodebuild_${num}_${essai}.log"; then
      garde="$essai"
      break
    fi
    echo "page $num, essai $essai : pas lue"
    # Les erreurs de xcodebuild, jamais les lignes du relevé (ce que dit VoiceOver ne va pas dans le journal public)
    grep -v '^BANC-VO' "sortie/xcodebuild_${num}_${essai}.log" | grep -E "error:" | head -3 || true
  done
  printf '%s\t%s\t%s\n' "$num" "$garde" "$page" >> sortie/retenus.txt
  if [ "$garde" = "aucun" ]; then
    echo "page $num : pas lue en $ESSAIS essais"
  else
    lues=$((lues + 1))
    echo "page $num : lue à l'essai $garde"
    if [ "$MONTRER" = "1" ]; then
      grep -E "BANC-VO" "sortie/xcodebuild_${num}_${garde}.log" || true
    fi
  fi
done
arreter_ecoute
echo "journal de VoiceOver : $(grep -c 'Will set element' sortie/journal_voiceover.ndjson) éléments choisis par VoiceOver, $(grep -c 'OutputRequest' sortie/journal_voiceover.ndjson) demandes de parole"
echo "pages lues : $lues sur $n"
[ "$lues" -eq "$n" ]
