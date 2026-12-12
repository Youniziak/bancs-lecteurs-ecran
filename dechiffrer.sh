#!/bin/sh
# Déchiffre le résultat d'un banc (l'artefact d'une exécution : resultats.tgz.chiffre et cle.chiffree), et le décompresse.
# Chaque exécution tire une clé au hasard, chiffre ses résultats avec (AES-256), puis chiffre cette clé avec la clé
# publique du dépôt (cle_publique_resultats.pem, RSA 4096). Seule la clé privée, gardée hors du dépôt, peut la rouvrir.
# Si la clé privée est perdue : en faire une nouvelle paire, remplacer cle_publique_resultats.pem, relancer le banc.
#   openssl genpkey -algorithm RSA -pkeyopt rsa_keygen_bits:4096 -out cle_privee_resultats.pem
#   openssl pkey -in cle_privee_resultats.pem -pubout -out cle_publique_resultats.pem
# Usage : ./dechiffrer.sh <dossier de l'artefact> <clé privée> <dossier de sortie>
# Sortie attendue : « déchiffré dans <dossier> », puis la liste des fichiers.
set -eu
[ $# -eq 3 ] || { echo "usage : $0 <dossier de l'artefact> <clé privée> <dossier de sortie>"; exit 2; }
mkdir -p "$3"
cle=$(mktemp)
trap 'rm -f "$cle"' EXIT
# La clé tirée sous Windows finit par une fin de ligne de Windows (\r\n) ; OpenSSL, sous Windows, ne la garde pas dans
# la phrase de passe, mais sous Linux il garderait le \r : on l'enlève (premier essai, « bad decrypt »).
openssl pkeyutl -decrypt -inkey "$2" -pkeyopt rsa_padding_mode:oaep -in "$1/cle.chiffree" | tr -d '\r' > "$cle"
if [ ! -s "$cle" ]; then
  echo "erreur : cette clé privée ne va pas avec la clé publique qui a chiffré ce résultat (ou le dossier n'est pas un artefact d'un banc)">&2
  exit 1
fi
openssl enc -d -aes-256-cbc -pbkdf2 -iter 200000 -in "$1/resultats.tgz.chiffre" -pass "file:$cle" | tar -xzf - -C "$3"
echo "déchiffré dans $3"
find "$3" -type f | sort | head -60
