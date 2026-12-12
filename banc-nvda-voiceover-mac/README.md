# Banc NVDA et VoiceOver

Commencé le 10 décembre 2026 dans un dépôt privé, rassemblé ici le 12 décembre 2026. Les résultats sont chiffrés avant d'être gardés, comme ceux des autres bancs du dépôt (voir le README principal, « Déchiffrer »).

Sur les machines de GitHub, [Guidepup](https://github.com/guidepup/guidepup) (licence MIT) pilote les vrais lecteurs d'écran :
- **NVDA** (sa version empaquetée par Guidepup, vérifiée par son empreinte), avec Chrome, sur Windows ;
- **VoiceOver**, avec WebKit (le moteur de Safari), sur macOS 15.

Pour chaque page : « élément suivant », un certain nombre de fois, puis « titre suivant » jusqu'au bout. Tout ce que le lecteur d'écran dit est gardé, mot pour mot, dans `sortie/` : `<lecteur>_parcours.txt`, `<lecteur>_titres.txt`, `<lecteur>_journal.json`, avec des captures de la page.

## Lancer

À la main (onglet Actions de GitHub, ou en ligne de commande) ; un envoi sur main qui touche le banc lui fait lire sa page d'essai :

```
gh workflow run banc-nvda-voiceover-mac.yml --repo Youniziak/bancs-lecteurs-ecran --ref main -f adresse=https://www.okeenea.com -f pas=160
```

Réponse attendue : une adresse `https://github.com/Youniziak/bancs-lecteurs-ecran/actions/runs/…`. Les résultats arrivent dans les fichiers `banc-nvda-resultats-chiffres` et `banc-voiceover-resultats-chiffres` (à déchiffrer avec `dechiffrer.sh`) de l'exécution.

Pour entendre aussi la touche Tab, comme une personne qui se déplace au clavier, ajouter `-f tabs=75` (le nombre d'appuis) ; `-f pas=0` saute le parcours élément par élément. Après chaque Tab, `<lecteur>_tabulation.txt` garde tout ce que le lecteur a dit depuis le Tab précédent. Dans Safari, Tab ne passe d'habitude que par les champs de formulaire : la tabulation sert surtout avec NVDA.

Sans adresse, le banc lit sa page d'essai, `demo/fautes.html`, avec quatre fautes posées exprès (un bouton sans nom, un lien-image sans texte alternatif, un lien nommé « home » en anglais, un titre de niveau 3 après le niveau 1) et un bouton bien nommé pour comparer. Chaque faute doit s'entendre.

## Plusieurs pages, sur plusieurs machines

Pour un site entier : une liste de pages (`listes/…` dans ce dossier, une adresse par ligne), partagée entre plusieurs machines (`lots`, en JSON) ; chaque machine lit une page sur N. Pour le site d'Okeenea, le parcours et la tabulation s'arrêtent au début du pied de page (`fin`, `fin_tab`) : il est pareil sur toutes les pages, et déjà lu sur la page d'accueil.

```
gh workflow run banc-nvda-voiceover-mac.yml --repo Youniziak/bancs-lecteurs-ecran --ref main -f lecteurs=nvda -f liste=listes/okeenea_site.txt -f lots='[1,2,3,4,5,6]' -f pas=400 -f tabs=150 -f fin='^\s*(notre société|our company)\s*$' -f fin_tab='histoire et engagements|about okeenea'
```

Une expression sans majuscule ignore la casse ; avec une majuscule, elle la respecte. Pour le test de chaos, l'expression
en majuscules : `fin='^\s*(NOTRE SOCIÉTÉ|OUR COMPANY)\s*$'`. Le 12 décembre, avec les services d'autres sites coupés,
VoiceOver lisait le bouton du menu « Notre société » comme un simple texte, et l'expression sans majuscule arrêtait la
lecture en haut de la page (exécution 49024305291). Le pied de page est en majuscules à l'écran (mise en forme) ; sans
feuille de style, il ne l'est plus : la lecture va alors jusqu'au bout de la page.

Réponse attendue : une adresse `https://github.com/Youniziak/bancs-lecteurs-ecran/actions/runs/…`, puis une tâche par machine (« nvda (1) », « nvda (2) »…). Chaque machine donne un fichier `banc-nvda-resultats-chiffres-<n>` (à déchiffrer), avec un dossier par page (`<numéro>_<page>/`) et `nvda_index.tsv` (une ligne par page : nombre de phrases relevées, durée, erreur éventuelle).

La fenêtre des cookies du site d'Okeenea est refusée par le navigateur (« Non merci »), pas par le lecteur d'écran : elle a été lue à part, sur la page d'accueil.

Sur un site entier, `-f captures=0` enlève les captures d'écran : le texte suffit, et les captures (1 à 2 Mo chacune) remplissent vite le stockage de GitHub. Par exemple, VoiceOver sur les 57 pages qu'il n'avait pas lues (les pages du site, sans l'échantillon), sur deux machines :

```
gh workflow run banc-nvda-voiceover-mac.yml --repo Youniziak/bancs-lecteurs-ecran --ref main -f lecteurs=voiceover -f liste=listes/okeenea_vo_reste.txt -f lots='[1,2]' -f pas=400 -f tabs=0 -f modes=parcours,titres -f captures=0 -f fin='^\s*(notre société|our company)\s*$'
```

Réponse attendue : comme plus haut, avec « voiceover (1) » et « voiceover (2) ». Chaque fichier `banc-voiceover-resultats-chiffres-<n>` (à déchiffrer) n'a que du texte : `voiceover_parcours.txt`, `voiceover_titres.txt` et `voiceover_journal.json` par page, et `voiceover_index.tsv`. Les numéros des dossiers suivent la liste lue, pas celle du site entier : on les rapproche par le nom de la page.

À chaque envoi sur main qui touche le banc, le banc lit `listes/essai.txt` : la page aux fautes posées exprès, puis `demo/site_1.html` et `demo/site_2.html`, faites comme les pages du site d'Okeenea (tout dans `main`, pied de page qui commence par « NOTRE SOCIÉTÉ » ou « OUR COMPANY »). Chacune a ses fautes ; le lien sans nom placé après le début du pied de page ne doit pas être lu.

## Test de chaos : lire quand les choses vont mal

L'entrée `perturbation` fait lire les pages dans de mauvaises conditions, toujours dans le navigateur du banc (le
serveur du site voit des visites ordinaires) :

- `services` : les services d'autres sites ne répondent pas (tout ce qui ne vient pas du site lui-même). `site_propre` :
  des sites à laisser passer, séparés par des virgules (par exemple l'hébergement du site, `cdn.prod.website-files.com`
  pour un site Webflow) ; `bloquer` : ne couper que ces sites-là.
- `sansjs` : sans JavaScript.
- `sanscss` : sans feuilles de style (le contenu caché par la mise en forme devient lisible).
- `etroit` : fenêtre de 320 pixels de large (la mise en page des téléphones).
- `lente` : connexion lente, 400 kbit/s et 400 ms. Seulement avec Chrome, donc NVDA ; sur une vraie adresse (une page
  ouverte depuis le disque ne passe pas par le réseau). Le relevé dit en combien de secondes la page s'est chargée.

Chaque relevé finit par une ligne `=== perturbation : … ===`. D'abord la page d'essai, qui a une phrase témoin par
perturbation (`demo/chaos.html`, liste `listes/chaos.txt`) :

```
gh workflow run banc-nvda-voiceover-mac.yml --repo <compte>/bancs-lecteurs-ecran -f liste=listes/chaos.txt -f perturbation=sansjs
```

Réponse attendue, dans les mots des deux lecteurs : sans perturbation, « Texte ajouté par le script » et « Texte ajouté
grâce à un service extérieur » sont lus, « Texte caché par la mise en forme » et « Texte affiché seulement sur un petit
écran » ne le sont pas ; `sansjs` enlève les deux premières (c'est le script qui les écrit), `services` la deuxième
(sa bibliothèque vient de jsDelivr) ; `sanscss` fait lire la troisième et la quatrième (sans feuille de style, plus rien
n'est caché), `etroit` la quatrième. Vérifié le 12 décembre : VoiceOver (exécutions 49022798190 à 49022820370) et NVDA
(49023813328, 49023820813, 49023822979, 49023824937, 49023826972), chacun exactement comme attendu.

Une page où rien ne s'atteint au clavier (ni lien, ni bouton, ni champ) : Guidepup place NVDA dans la page avec la
touche Tab, et ce Tab sort alors de la page. NVDA ne lit pas la page : la première version de la page d'essai, sans lien,
n'a donné que « expanded », « list » et des phrases vides (exécutions 49022798190 à 49022820370). La page d'essai a donc
un lien, et le relevé de NVDA d'une page sans rien d'atteignable finit par « === attention : rien sur cette page ne
s'atteint au clavier ; NVDA a pu lire la barre du navigateur au lieu de la page === ». Faute posée exprès pour le
vérifier : `demo/rien_au_clavier.html` (liste `listes/placement.txt`). Le 12 décembre (exécution 49023813328) : la page
avec un lien est lue en entier, la page sans rien d'atteignable redonne « expanded », « list », avec la marque.
VoiceOver se place autrement : il a lu en entier la première version de la page d'essai, sans lien.

Sans JavaScript (`sansjs`), le banc ne pouvait pas empêcher le clic de placement de Guidepup d'ouvrir un lien : son
bloqueur est un script. Le 12 décembre, sur la page Paris du site d'Okeenea, la page a changé trois fois de suite avant
la lecture des titres (exécution 49024307203). Pendant le placement, le banc bloque maintenant aussi toute navigation de
la page dans le navigateur (`bloquerNavigation`, dans `tests/verif_page.js`). Faute posée exprès :
`demo/lien_au_milieu.html`, dans `listes/placement.txt`. Vérifié le 12 décembre (exécution 49027578700, `sansjs`) :
NVDA lit cette page en entier, sans en changer. (Sur ces pages d'essai, la liste des titres reste vide : leur seul titre
est tout en haut, là où NVDA est placé, et « titre suivant » cherche après lui.)

## Ce qu'on peut affirmer

Les phrases que le lecteur d'écran a produites, dans l'ordre. Pas le ressenti d'une personne aveugle, ni la voix exacte. NVDA et VoiceOver tournent en anglais : leurs mots à eux (« button », « heading ») sont en anglais, le texte de la page reste en français.

## Minutes

Dans un dépôt public, les machines ordinaires de GitHub sont gratuites.

## Paquets (lus avant d'être utilisés, le 10 décembre)

`@guidepup/guidepup` 0.40.0, `@guidepup/playwright` 0.21.0, `@guidepup/setup` 0.29.3 (MIT), `@playwright/test` 1.65.1 : des versions de plus de deux semaines. `setup` règle le système de la machine de GitHub (VoiceOver pilotable, Ne pas déranger) et télécharge les lecteurs d'écran depuis les publications de Guidepup sur GitHub, vérifiées par leur empreinte (fichier `manifest.json` de `@guidepup/guidepup`).

## Essais sur la page d'essai (fautes posées exprès)

Avant de lire un vrai site, chaque façon de lire a fait entendre les quatre fautes de `demo/fautes.html`.

- 10 décembre, NVDA, élément suivant : « button, , same page, link, Unlabeled graphic, … , same page, link, home », « heading, level 3, Un titre de niveau 3 après le niveau 1 », « button, Envoyer le message ». Au bout de la page, le banc entend NVDA répéter la dernière ligne (« Fin de la page d'essai. »), à chaque « élément suivant ».
- 10 décembre, VoiceOver, élément suivant : « button », « link fautes.html », « link home », « heading level 3 Un titre de niveau 3 après le niveau 1 », « Envoyer le message button ».
- 10 décembre, NVDA, touche Tab (exécution 48561630134) : « button », « To get missing image descriptions, open the context menu., Unlabeled graphic, same page, link », « home, same page, link », « Envoyer le message, button ». Après le dernier élément, Tab sort de la page vers la barre de Chrome.

## Le relevé vient-il bien de la bonne page ?

Le 10 décembre (exécution 48597990893), sur 5 des 66 pages du site d'Okeenea, la liste des titres de NVDA était celle d'une autre page : le navigateur avait changé de page juste avant la lecture. Cause pas trouvée (piste : le clic que fait Guidepup au milieu de la page avant de lire). Depuis, `tests/verif_page.js` vérifie deux choses :

- l'adresse : si le navigateur n'est plus sur la page à lire juste avant la lecture, le banc rouvre la page (trois essais, puis une erreur) ; s'il en est sorti pendant la lecture, le relevé finit par « === attention : la page a changé pendant la lecture, … === » ;
- le titre de niveau 1 : s'il manque dans la liste des titres, elle finit par « === attention : le titre de niveau 1 de la page, « … », n'est pas dans cette liste : elle vient peut-être d'une autre page === ».

Essai sans lecteur d'écran, sur des fautes posées exprès : `node tests/essai_verif_page.js`. Réponse attendue : 23 lignes « ok », puis « Tous les essais donnent le résultat attendu. » (Les dernières comptent ce qui s'atteint au clavier, l'expression d'arrêt et le clic de placement sans JavaScript : voir le test de chaos.) Sur les 66 listes de titres de NVDA et les 63 de VoiceOver du 10 décembre, le contrôle du titre de niveau 1 signale les 5 mauvaises, et aucune autre. Le 11 décembre, il a tourné avec les vrais lecteurs sur GitHub : NVDA sur 5 pages (exécution 48719026380), VoiceOver sur 10 pages (48718765677 et 48719970908). Aucune alerte, et chaque liste commence bien par le titre de niveau 1 de sa page. Le défaut ne s'est pas reproduit : le contrôle n'a donc pas encore sonné sur une vraie autre page.

## Fenêtres qui s'ouvrent pendant la lecture (VoiceOver)

Le 10 décembre, deux fenêtres ont arrêté des lectures de VoiceOver avant la fin : « Quick Note » de macOS (6 parcours, 4 listes de titres), et celle des cookies du site (1 page). Deux corrections, le 11 décembre :

- les coins actifs de l'écran sont coupés avant de lire (étape « Couper les coins actifs de l'écran » du workflow). Le coin en bas à droite ouvre Quick Note par défaut, et le pointeur, qui suit VoiceOver, peut y arriver. Dans le journal de l'étape, attendu : les 4 lignes `"wvous-…-corner" = 1;` ;
- sur la première page, le banc attend la fenêtre des cookies jusqu'à 20 secondes avant de la refuser ; le refus vaut pour les pages suivantes. Si une fenêtre de cookies ou Quick Note parle quand même pendant la lecture, le relevé le dit : « === attention : une fenêtre s'est ouverte par-dessus la page (cookies ou Quick Note) === ».

Relectures du 11 décembre, avec ces corrections : 10 pages, aucune fenêtre, toutes lues jusqu'au début du pied de page. La piste du coin actif en sort appuyée, pas prouvée.


## Historique

- 12 décembre 2026 : rassemblé dans le dépôt public, résultats chiffrés (clé publique du dépôt) ; liste `listes/okeenea_audit_ara.txt`, les 10 pages d'un audit RGAA.
- 12 décembre 2026, le soir : test de chaos (entrée `perturbation`), page d'essai `demo/chaos.html`.
- 12 décembre 2026, la nuit : pendant le placement de NVDA, la navigation de la page est bloquée dans le navigateur (le bloqueur en script ne marche pas sans JavaScript).
- 12 décembre 2026, la nuit : `fin` et `fin_tab` respectent la casse quand ils ont une majuscule.
- 12 décembre 2026, la nuit : la page d'essai du test de chaos reçoit un lien (NVDA ne pouvait pas s'y placer) ; marque « rien sur cette page ne s'atteint au clavier » et sa faute posée, `demo/rien_au_clavier.html`.
