# Banc Safari

Version 0.3, 14 décembre 2026.

Sur une machine macOS de GitHub, VoiceOver lit une page dans le vrai Safari. Le banc VoiceOver de `main` lit les pages
dans WebKit, le moteur de Safari, piloté par Playwright : ce n'est pas Safari lui-même. Or le RGAA demande VoiceOver
avec Safari. Kévin a dit oui à cet essai le 14 décembre (« vas-y, essaye Safari »).

## Premier essai

Une page à nous (`page/page_essai.html`) : aucune visite d'un site. Safari l'ouvre, puis VoiceOver entre dans la page
comme le fait `navigateToWebContent()` de @guidepup/playwright 0.21.0, et avance élément par élément.

Résultat attendu, en dernière ligne : « 8 texte(s) sur 8 entendus dans l'ordre ». Le journal de ce que dit VoiceOver
et une capture d'écran sont gardés dans les résultats du passage (`banc-safari-resultats`). Comme c'est une page à
nous, ils ne sont pas chiffrés.

## Les pages du site

Après l'essai sur notre page, et seulement s'il a réussi, VoiceOver lit dans Safari les pages de
`listes/okeenea_audit.txt`, une visite chacune (accord de Kévin du 14 décembre), jusqu'à la fin de la page : quand les
8 dernières phrases n'ont plus que deux valeurs au plus, car VoiceOver redit alors le dernier élément. 700 éléments au
plus par page.

Ce que dit VoiceOver sur ces pages est chiffré : une clé tirée au hasard (AES-256), elle-même chiffrée avec
`cle_publique_audit.pem` (RSA 4096), une clé faite pour ce banc et le banc Firefox. Sa partie secrète est gardée hors du
dépôt, dans l'espace de travail de Claude, et sera effacée à la fin du stage de Kévin. Le journal public ne montre que
des nombres.

## Historique

- 0.3, 14 décembre 2026 : les pages du site (accueil, feux sonores), avec des résultats chiffrés.
- 0.2, 14 décembre 2026 : sur un Mac Intel (macos-15-intel), avec l'accord de Kévin (« Oui »). Deux fois de suite,
  GitHub n'a trouvé aucun Mac à puce Apple (macos-15) libre en 15 minutes ; il prévient que ces Mac manquent en ce
  moment.
- 0.1, 14 décembre 2026 : premier essai, sur une page à nous.
