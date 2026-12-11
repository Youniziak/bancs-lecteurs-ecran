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
openssl pkeyutl -decrypt -inkey "$2" -pkeyopt rsa_padding_mode:oaep -in "$1/cle.chiffree" -out "$cle"
openssl enc -d -aes-256-cbc -pbkdf2 -iter 200000 -in "$1/resultats.tgz.chiffre" -pass "file:$cle" | tar -xzf - -C "$3"
echo "déchiffré dans $3"
find "$3" -type f | sort | head -60
