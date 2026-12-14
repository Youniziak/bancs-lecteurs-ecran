# Banc Safari

Version 0.2, 14 décembre 2026.

Sur une machine macOS de GitHub, VoiceOver lit une page dans le vrai Safari. Le banc VoiceOver de `main` lit les pages
dans WebKit, le moteur de Safari, piloté par Playwright : ce n'est pas Safari lui-même. Or le RGAA demande VoiceOver
avec Safari. Kévin a dit oui à cet essai le 14 décembre (« vas-y, essaye Safari »).

## Premier essai

Une page à nous (`page/page_essai.html`) : aucune visite d'un site. Safari l'ouvre, puis VoiceOver entre dans la page
comme le fait `navigateToWebContent()` de @guidepup/playwright 0.21.0, et avance élément par élément.

Résultat attendu, en dernière ligne : « 8 texte(s) sur 8 entendus dans l'ordre ». Le journal de ce que dit VoiceOver
et une capture d'écran sont gardés dans les résultats du passage (`banc-safari-resultats`). Comme c'est une page à
nous, ils ne sont pas chiffrés.

## La suite

- Les pages du site d'Okeenea, seulement avec l'accord de Kévin pour chaque série de visites, avec des résultats
  chiffrés comme ceux des autres bancs.

## Historique

- 0.2, 14 décembre 2026 : sur un Mac Intel (macos-15-intel), avec l'accord de Kévin (« Oui »). Deux fois de suite,
  GitHub n'a trouvé aucun Mac à puce Apple (macos-15) libre en 15 minutes ; il prévient que ces Mac manquent en ce
  moment.
- 0.1, 14 décembre 2026 : premier essai, sur une page à nous.
