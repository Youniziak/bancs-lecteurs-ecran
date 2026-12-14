# Bancs de lecteurs d'écran

Ces bancs font lire des pages web par de vrais lecteurs d'écran, sur les machines de GitHub. Ils gardent, mot pour mot,
ce que les lecteurs d'écran disent. On ne devine pas ce qu'un lecteur d'écran dirait : on l'écoute.

- `banc-jaws/` : JAWS 2026, sur Windows, avec Chrome.
- `banc-voiceover-ios/` : VoiceOver d'iOS, dans Safari, sur un iPhone simulé (Xcode 27). En essai : le même test
  sur un vrai iPhone, chez BrowserStack.
- `banc-nvda-voiceover-mac/` : NVDA avec Chrome, sur Windows, et VoiceOver de macOS avec WebKit (le moteur de Safari),
  pilotés par Guidepup (licence MIT). Rassemblé ici le 12 décembre 2026.
- `banc-talkback/` : TalkBack d'Android 14, avec Chrome, dans un émulateur. Rassemblé ici le 12 décembre 2026.
- `.github/workflows/tous-les-lecteurs.yml`, `recuperer.sh` et `cote_a_cote.py` : les cinq lecteurs en une seule
  commande, puis leurs mots côte à côte (12 décembre 2026). Guide pour démarrer : `DEMARRER.md`.

## Les règles

- On ne modifie pas les lecteurs d'écran. On passe par ce qu'ils offrent eux-mêmes : les voix de Windows pour JAWS,
  l'interface de test d'Apple pour VoiceOver.
  Une exception : TalkBack, logiciel libre (licence Apache 2.0), est compilé avec une petite retouche qui recopie ce
  qu'il dit et reçoit les gestes du banc (`banc-talkback/README.md`). Ce TalkBack retouché ne doit jamais aller sur un
  vrai téléphone.
- On respecte leurs licences et leurs limites. JAWS tourne en mode de démonstration : 40 minutes par machine, sans
  jamais contourner cette limite. Le vrai iPhone de BrowserStack passe par leur plan gratuit (100 minutes) : ce banc
  ne se lance qu'à la main.
- Une piste n'est pas un résultat. Chaque banc lit d'abord des pages avec des fautes posées exprès (`demo/`). Tant
  qu'il ne les fait pas entendre, on ne croit pas ce qu'il dit des autres pages.
- Les pages lues sont des pages web publiques (listes dans `listes/`).

## Les résultats sont chiffrés

Le code est public. Les relevés ne le sont pas : à la fin de chaque exécution, tout ce que le banc a gardé est chiffré
avec une clé tirée au hasard (AES-256). Cette clé est elle-même chiffrée avec la clé publique du dépôt
(`cle_publique_resultats.pem`, RSA 4096). Seule la clé privée, gardée hors du dépôt, peut tout rouvrir. Les deux
fichiers chiffrés sont rangés dans l'artefact de l'exécution, pour 7 jours. Le journal public de l'exécution ne montre
pas ce que disent les lecteurs d'écran, sauf pour les pages d'essai du banc.

Pour lire un résultat : télécharger l'artefact dans un dossier, puis

```
./dechiffrer.sh <dossier de l'artefact> <clé privée> resultats/
```

Réponse attendue : « déchiffré dans resultats/ », puis la liste des fichiers.

## Tous les lecteurs en une seule commande

Le guide pas à pas est dans `DEMARRER.md` : copier le dépôt, créer sa clé, lancer, récupérer, mettre côte à côte.

```
gh workflow run tous-les-lecteurs.yml --repo Youniziak/bancs-lecteurs-ecran -f liste=listes/<fichier>.txt
./recuperer.sh <numéro de l'exécution> <clé privée> resultats/
python3 cote_a_cote.py resultats/ > rapport.md
```

La première ligne fait lire la même liste par JAWS, NVDA, VoiceOver sur Mac, TalkBack et VoiceOver sur iPhone, dans la
même exécution ; sans liste, chacun lit les pages d'essai. La deuxième télécharge et déchiffre tous les résultats. La
troisième met leurs mots côte à côte, page par page : les titres rapprochés d'un lecteur à l'autre (niveau différent,
titre absent, titre dit en plusieurs arrêts, saut de niveau), puis les mots de chaque lecteur.

## Lancer un banc

Chaque envoi sur `main` qui touche un banc le lance sur ses pages d'essai. À la main :

```
gh workflow run banc-jaws.yml --repo Youniziak/bancs-lecteurs-ecran -f liste=listes/<fichier>.txt
gh workflow run banc-voiceover-ios.yml --repo Youniziak/bancs-lecteurs-ecran -f adresses='https://…|https://…'
gh workflow run banc-voiceover-ios-browserstack.yml --repo Youniziak/bancs-lecteurs-ecran
gh workflow run banc-nvda-voiceover-mac.yml --repo Youniziak/bancs-lecteurs-ecran -f liste=listes/<fichier>.txt
gh workflow run banc-talkback.yml --repo Youniziak/bancs-lecteurs-ecran -f liste=listes/<fichier>.txt
```

Réponse attendue : une ligne qui commence par `https://github.com/Youniziak/bancs-lecteurs-ecran/actions/runs/`.

Les machines ordinaires de GitHub sont gratuites pour un dépôt public. Les minutes d'iPhone de BrowserStack sont
comptées.

## Entretien automatique

- Un essai léger (`.github/workflows/essai.yml`) tourne à chaque envoi sur main, sur chaque proposition, et à la
  demande. Il lance les essais de `cote_a_cote.py`, et relit les fichiers de flux et de Dependabot d'après les schémas
  de GitHub. Il ne lance aucun banc.
- Dependabot (`.github/dependabot.yml`) ne suit que les outils de l'auteur (`Youniziak/…`), pour l'instant le flux
  commun d'acceptation de copie-pages. Chaque nouvelle version arrive par une proposition, qui passe par l'essai, puis
  est acceptée toute seule par ce flux commun, qui relance ensuite l'essai sur main.
- Les actions des bancs ne sont pas suivies : une mise à jour ne serait vraiment essayée qu'en relançant les bancs.

## Licence

Le code (scripts, workflows, pages d'essai, listes) : EUPL 1.2, la licence publique de l'Union européenne (fichier
`LICENSE`). Qui modifie ces bancs et les diffuse,
ou les propose en service en ligne, doit partager ses modifications sous la même licence. La licence ne donne aucun
droit sur les noms ni les marques de l'auteur.

Les textes (les fichiers `.md` : README, guides, explications) : Creative Commons Attribution - Partage dans les
mêmes conditions 4.0 International, CC BY-SA 4.0 (fichier `LICENCE-TEXTES.txt`). Qui les reprend doit citer
« Youniziak (Exylia Project), bancs-lecteurs-ecran », avec l'adresse du dépôt, et partager sa version sous la même
licence.

L'auteur garde ses droits : il peut aussi diffuser son code et ses textes sous d'autres licences. Ce qui a déjà été
diffusé sous EUPL ou CC BY-SA le reste.

Double licence : pour utiliser ces bancs d'une façon que l'EUPL ne permet pas, par exemple dans un produit fermé, une
licence commerciale peut être demandée à l'auteur (Youniziak, Exylia Project), en ouvrant un ticket dans ce dépôt.

Contributions : elles ne sont acceptées qu'avec un accord écrit, qui autorise l'auteur à diffuser la contribution sous
l'EUPL et sous d'autres licences, y compris commerciales (voir `CONTRIBUTING.md`).

Les logiciels pilotés gardent leurs propres licences : JAWS tourne en mode de démonstration, selon la licence de
Freedom Scientific ; Guidepup et Playwright sont sous licence MIT.
