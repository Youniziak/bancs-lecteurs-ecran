#!/bin/bash
# Fait lire les pages par VoiceOver sur l'iPhone simulé, une page par essai, et refait l'essai tant que la page n'est
# pas lue : l'iPhone simulé est redémarré avant chaque nouvel essai.
#
# Pourquoi : l'outil d'Apple (XCUIVoiceOverService) rate souvent, au hasard : VoiceOver ne répond plus au banc, ou
# Safari ne se lance pas (11 décembre 2026 : environ une page sur trois lue du premier coup). Quand un essai marche, il
# lit la page en entier. Le projet vofocus signale que seul un redémarrage de l'iPhone simulé répare VoiceOver muet.
#
# Usage, dans banc-voiceover-ios/ : ./lire_pages.sh <identifiant de l'iPhone simulé> <adresses séparées par « | »> [pas]
# Variables : ESSAIS (4 par défaut), essais au plus par page ; MONTRER=1 pour montrer dans le journal public ce que dit
# VoiceOver (pages d'essai du banc seulement).
# Sortie, dans sortie/ : construction.log ; xcodebuild_NN_E.log et Test_NN_E.xcresult pour la page NN, essai E ;
# retenus.txt, une ligne par page (numéro, essai gardé ou « aucun », adresse) ; journal_voiceover.ndjson, le journal de
# VoiceOver (processus « vot »), qui donne le texte entier des phrases coupées (completer.py).
# Ce que la sortie standard doit montrer à la fin : « pages lues : X sur Y ».
set -u
UDID="$1"
ADRESSES="$2"
PAS="${3:-60}"
ESSAIS="${ESSAIS:-4}"
MONTRER="${MONTRER:-0}"
TEMP="${RUNNER_TEMP:-/tmp}"
mkdir -p sortie
: > sortie/retenus.txt

ecouter() {
  xcrun simctl spawn "$UDID" log stream --level debug --style ndjson \
    --predicate 'process == "vot" AND (category == "VOTElement" OR category == "VOTWebPageMovement")' \
    >> sortie/journal_voiceover.ndjson 2>&1 &
  JOURNAL=$!
}

arreter_ecoute() {
  kill "$JOURNAL" 2>/dev/null || true
}

redemarrer() {
  arreter_ecoute
  xcrun simctl shutdown "$UDID" || true
  xcrun simctl boot "$UDID"
  xcrun simctl bootstatus "$UDID" -b > /dev/null
  xcrun simctl spawn "$UDID" defaults write com.apple.Accessibility VoiceOverTouchEnabled -bool true || true
  ecouter
}

# La page NN a-t-elle été lue d'après ce journal de xcodebuild ? Page affichée, VoiceOver a répondu, et au moins trois
# lignes lues.
lue() {
  local num="$1" log="$2" t="$TEMP/lignes_$1"
  awk -F'\t' -v n="$num" '$1 == "BANC-VO" && $2 == n' "$log" > "$t"
  grep -q "page affichée : true" "$t" || return 1
  if grep -q "=== VoiceOver ne répond pas ===" "$t"; then return 1; fi
  [ "$(awk -F'\t' '$3 ~ /^[0-9]+$/' "$t" | wc -l)" -ge 3 ]
}

echo "construction du test"
if ! xcodebuild build-for-testing -project BancVO.xcodeproj -scheme BancVO -destination "id=$UDID" \
     -derivedDataPath construction CODE_SIGN_IDENTITY=- > sortie/construction.log 2>&1; then
  grep -E "error:" sortie/construction.log | head -40
  exit 1
fi

ecouter
IFS='|' read -r -a PAGES <<< "$ADRESSES"
n=0
lues=0
for page in "${PAGES[@]}"; do
  n=$((n + 1))
  num=$(printf '%02d' "$n")
  garde="aucun"
  for essai in $(seq 1 "$ESSAIS"); do
    if [ "$n" -gt 1 ] || [ "$essai" -gt 1 ]; then
      redemarrer
    fi
    TEST_RUNNER_ADRESSES="$page" TEST_RUNNER_NUMERO="$n" TEST_RUNNER_PAS="$PAS" \
      xcodebuild test-without-building -project BancVO.xcodeproj -scheme BancVO -destination "id=$UDID" \
      -derivedDataPath construction -resultBundlePath "sortie/Test_${num}_${essai}.xcresult" \
      > "sortie/xcodebuild_${num}_${essai}.log" 2>&1
    if lue "$num" "sortie/xcodebuild_${num}_${essai}.log"; then
      garde="$essai"
      break
    fi
    echo "page $num, essai $essai : pas lue"
    grep -E "error:" "sortie/xcodebuild_${num}_${essai}.log" | head -3 || true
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
echo "journal de VoiceOver : $(grep -c 'Will set element' sortie/journal_voiceover.ndjson) éléments choisis par VoiceOver"
echo "pages lues : $lues sur $n"
[ "$lues" -eq "$n" ]
