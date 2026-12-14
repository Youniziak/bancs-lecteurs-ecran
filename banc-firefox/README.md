# Banc Firefox

Version 0.1, 14 décembre 2026.

Sur une machine Windows de GitHub, le vrai Firefox de la machine, piloté par geckodriver et Selenium. Kévin a choisi
cette voie le 14 décembre (« Utilise une machine GitHub ») : rien n'est installé dans l'environnement de Claude.

Le banc est dans ce dépôt public, sur une branche à part, parce que les machines de GitHub y sont gratuites. Dans le
dépôt privé de Kévin, GitHub a refusé de lancer la machine le 14 décembre : « The job was not started because recent
account payments have failed or your spending limit needs to be increased ». Kévin a dit oui à cet envoi (« Oui,
vas-y »).

## Premier essai : le « Zoom texte seulement »

Le but : vérifier, sur une page à nous, que le banc sait agrandir le texte seul à 200 %, comme Kévin le fait à la main
(menu Affichage, Zoom, « Zoom texte seulement », puis Ctrl et Plus six fois). Aucune visite d'un site.

Trois cas, qui doivent se distinguer : sans zoom ; texte seul (le texte double, le reste ne bouge pas) ; page entière
(le contrôle : tout grandit). Le banc zoome d'abord avec la fonction que Firefox appelle pour Ctrl et Plus ; si
Firefox la refuse, il envoie de vraies touches Ctrl et Plus à la fenêtre.

Résultat attendu, en dernière ligne : « 3 essai(s) sur 3 comme attendu ». Les captures et les mesures sont gardées
dans les résultats du passage (`banc-firefox-resultats`).

## La suite

- Les pages du site d'Okeenea (accueil, feux sonores), seulement avec l'accord de Kévin pour chaque série de visites,
  après ses propres vérifications. Leurs résultats seront chiffrés, comme ceux des autres bancs du dépôt.
- Peut-être NVDA avec Firefox, la combinaison de référence du RGAA sur ordinateur : à vérifier si c'est faisable.

## Historique

- 0.1, 14 décembre 2026 : premier essai du zoom texte seul, sur une page à nous.
