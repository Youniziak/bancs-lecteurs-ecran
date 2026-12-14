# Banc Firefox

Version 0.3, 14 décembre 2026.

Sur une machine Windows de GitHub, le vrai Firefox de la machine, piloté par geckodriver et Selenium. Kévin a choisi
cette voie le 14 décembre (« Utilise une machine GitHub ») : rien n'est installé dans l'environnement de Claude.

Le banc est dans ce dépôt public, sur une branche à part, parce que les machines de GitHub y sont gratuites. Dans le
dépôt privé de Kévin, GitHub a refusé de lancer la machine le 14 décembre : « The job was not started because recent
account payments have failed or your spending limit needs to be increased ». Kévin a dit oui à cet envoi (« Oui,
vas-y »).

## Premier essai : le « Zoom texte seulement »

Le but : vérifier, sur une page à nous, que le banc sait agrandir le texte seul à 200 %, comme Kévin le fait à la main
(menu Affichage, Zoom, « Zoom texte seulement », puis Ctrl et Plus jusqu'à 200 %). Aucune visite d'un site. Le banc
compte aussi les crans : combien d'appuis sur Ctrl et Plus il faut pour arriver à 200 %.

Trois cas, qui doivent se distinguer : sans zoom ; texte seul (le texte double, le reste ne bouge pas) ; page entière
(le contrôle : tout grandit). Le banc zoome d'abord avec la fonction que Firefox appelle pour Ctrl et Plus ; si
Firefox la refuse, il envoie de vraies touches Ctrl et Plus à la fenêtre.

Résultat attendu, en dernière ligne : « 3 essai(s) sur 3 comme attendu ». Les captures et les mesures sont gardées
dans les résultats du passage (`banc-firefox-resultats`).

## Les pages du site

Après l'essai sur notre page, et seulement s'il a réussi, le banc ouvre les pages de `listes/okeenea_audit.txt`, une
fois chacune (accord de Kévin du 14 décembre pour ces visites). Pour chaque page : il refuse le bandeau de cookies s'il
trouve un bouton de refus, mesure la page, prend une capture de l'écran et de la page entière, passe le texte seul à
200 %, puis mesure et capture de nouveau. Les mesures sont générales (liens, boutons, images, vidéos, titres, champs :
place, caché ou non, hors de l'écran, coupé par un parent, ce qui est dessus) : aucun texte du site n'est dans ce code.

Les résultats du site sont chiffrés : une clé tirée au hasard (AES-256), elle-même chiffrée avec `cle_publique_audit.pem`
(RSA 4096), une clé faite pour ce banc et le banc Safari. Sa partie secrète est gardée hors du dépôt, dans l'espace de
travail de Claude, et sera effacée à la fin du stage de Kévin. Le journal public ne montre que des nombres.

## La suite

- Peut-être NVDA avec Firefox, la combinaison de référence du RGAA sur ordinateur : à vérifier si c'est faisable.
- Peut-être NVDA avec Firefox, la combinaison de référence du RGAA sur ordinateur : à vérifier si c'est faisable.

## Historique

- 0.3, 14 décembre 2026 : les pages du site (accueil, feux sonores), avec des résultats chiffrés.
- 0.2, 14 décembre 2026 : l'accès à la fonction de zoom de Firefox passe par MOZ_REMOTE_ALLOW_SYSTEM_ACCESS=1 (Firefox
  161 le refuse par les « capabilities ») ; le zoom va jusqu'à 200 %, au lieu de six crans ; la console de Windows
  écrit en UTF-8. Au premier passage, avec les touches, six crans ont donné 160 % environ.
- 0.1, 14 décembre 2026 : premier essai du zoom texte seul, sur une page à nous.
