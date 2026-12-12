#!/bin/sh
# Télécharge tous les résultats chiffrés d'une exécution (tous-les-lecteurs.yml, ou un seul banc), et les déchiffre,
# un dossier par artefact (banc-jaws-resultats-chiffres-1, banc-nvda-resultats-chiffres-1, …).
# Il faut gh (GitHub CLI), connecté au compte qui a le dépôt, et la clé privée qui va avec cle_publique_resultats.pem.
# Usage : ./recuperer.sh <numéro de l'exécution> <clé privée> <dossier de sortie> [<compte>/<dépôt>]
# Le numéro de l'exécution est à la fin de son adresse : …/actions/runs/<numéro>.
# Sortie attendue : une ligne « déchiffré : <artefact> » par artefact, puis « <N> artefact(s) déchiffré(s) dans <dossier> ».
# Ensuite : python3 cote_a_cote.py <dossier de sortie> > rapport.md
set -eu
[ $# -ge 3 ] || { echo "usage : $0 <numéro de l'exécution> <clé privée> <dossier de sortie> [<compte>/<dépôt>]"; exit 2; }
run=$1; cle=$2; sortie=$3
ici=$(cd "$(dirname "$0")" && pwd)
depot=${4:-$(git -C "$ici" remote get-url origin | sed -E 's#^.*github\.com[:/]##; s#\.git$##')}
[ -f "$cle" ] || { echo "clé privée introuvable : $cle"; exit 2; }
chiffre=$(mktemp -d)
trap 'rm -rf "$chiffre"' EXIT
gh run download "$run" --repo "$depot" -D "$chiffre"
n=0
for a in "$chiffre"/*/; do
  [ -f "$a/cle.chiffree" ] && [ -f "$a/resultats.tgz.chiffre" ] || continue
  nom=$(basename "$a")
  "$ici/dechiffrer.sh" "$a" "$cle" "$sortie/$nom" > /dev/null
  echo "déchiffré : $nom"
  n=$((n + 1))
done
echo "$n artefact(s) déchiffré(s) dans $sortie"
[ "$n" -gt 0 ]
