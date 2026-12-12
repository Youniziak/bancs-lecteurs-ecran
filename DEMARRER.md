# Démarrer avec les bancs de lecteurs d'écran

Version 0.2 du 12 décembre 2026. État : vérifié sur les pages d'essai. Exécution 49003027976 : JAWS, NVDA, VoiceOver
sur Mac et TalkBack lisent les trois pages, l'iPhone simulé deux sur trois. Exécution 49012189337, après les
corrections (TalkBack et l'iPhone) : l'iPhone lit les trois pages. Les cinq lecteurs entendent toutes les fautes posées
de `demo/fautes.html`. Pas encore essayé par quelqu'un d'autre sur une copie neuve du dépôt.

Ce guide sert à faire lire vos propres pages par les cinq lecteurs d'écran des bancs, puis à mettre leurs mots côte à
côte. Il faut une copie du dépôt, votre propre clé de chiffrement, une liste de pages, puis une seule commande.

Les bancs ne remplacent pas les essais avec des personnes qui utilisent un lecteur d'écran. Ils les préparent : ils
disent, mot pour mot, ce que chaque lecteur annonce.

## Ce qu'il faut

- Un compte GitHub. Pour un dépôt public, les machines de GitHub sont gratuites.
- Sur votre ordinateur : git, OpenSSL, Python 3, et gh (l'outil de GitHub en ligne de commande), connecté à votre
  compte (`gh auth login`).
- Avoir lu les avertissements, à la fin de ce guide.

## 1. Copier le dépôt

Sur GitHub, ouvrez le dépôt `Youniziak/bancs-lecteurs-ecran` et faites-en une copie avec le bouton « Fork ». Puis, sur
votre ordinateur :

```
git clone https://github.com/<votre compte>/bancs-lecteurs-ecran
cd bancs-lecteurs-ecran
```

Réponse attendue : un dossier `bancs-lecteurs-ecran`, avec `README.md`, ce guide et les dossiers `banc-…`.

Dans votre copie sur GitHub, ouvrez l'onglet « Actions » : GitHub demande d'accepter les workflows d'une copie. Acceptez.

## 2. Créer votre clé

Chaque banc chiffre ses résultats avec la clé publique du dépôt (`cle_publique_resultats.pem`). Avec celle d'origine,
vous ne pourriez pas lire vos résultats. Créez votre paire de clés, en gardant la clé privée hors du dépôt :

```
openssl genpkey -algorithm RSA -pkeyopt rsa_keygen_bits:4096 -out ~/cle_privee_resultats.pem
openssl pkey -in ~/cle_privee_resultats.pem -pubout -out cle_publique_resultats.pem
git add cle_publique_resultats.pem
git commit -m "Ma clé publique pour les résultats"
git push
```

Réponse attendue : pendant que la clé se fabrique, OpenSSL affiche une ligne de points et de signes « + » : c'est
normal. Ensuite, aucune erreur ; `git push` finit par une ligne avec `main -> main`.

La clé privée (`~/cle_privee_resultats.pem`) ne va jamais dans le dépôt. Qui l'a peut lire tous vos résultats. Sans
elle, personne ne peut les lire, vous non plus : gardez-en une copie sûre.

## 3. Essayer d'abord sur les pages d'essai

Une piste n'est pas un résultat : avant de croire ce que disent les bancs de vos pages, vérifiez qu'ils font entendre
les fautes posées exprès dans `demo/fautes.html`. Lancez la commande sans liste :

```
gh workflow run tous-les-lecteurs.yml --repo <votre compte>/bancs-lecteurs-ecran
```

Ou, sur GitHub : onglet « Actions », « tous-les-lecteurs », « Run workflow », champ « liste » vide, « Run workflow ».

Réponse attendue : pas de message d'erreur. L'exécution apparaît dans l'onglet « Actions », avec un travail par lecteur :
`jaws`, `nvda`, `voiceover-mac`, `talkback` et `voiceover-ios`. Deux travaux sont sautés (« nvda / voiceover » et
« voiceover-mac / nvda ») : c'est normal, NVDA et VoiceOver sur Mac partagent un banc. Durées mesurées le 12 décembre
2026 : JAWS, NVDA et VoiceOver sur Mac 5 à 6 minutes chacun, TalkBack 12 minutes, l'iPhone simulé 44 à 71 minutes. Les
travaux tournent en même temps : comptez une heure environ, parfois un peu plus.

L'iPhone simulé rate souvent un essai : parfois VoiceOver répète les textes et oublie le niveau des titres, parfois le
Mac de GitHub n'arrive plus à ouvrir ou à fermer Safari. Le banc refait alors la page, jusqu'à 6 fois, en redémarrant
l'iPhone simulé. Si une page n'est toujours pas lue, le travail `voiceover-ios` finit en rouge (« pages lues : 2 sur
3 » à la fin de son étape « VoiceOver lit les pages »). Les résultats des pages lues sont gardés quand même, et le
rapport dit quelle page manque (« Pas lue par : VoiceOver sur iPhone »). Pour refaire seulement l'iPhone, la même
commande, avec `-f lecteurs=voiceover-ios`.

Quand l'exécution est finie (même si `voiceover-ios` est rouge), faites les étapes 5 et 6, puis ouvrez le rapport à la
page « fautes.html (page d'essai) ».
Réponse attendue :
- dans « Les titres, d'un lecteur à l'autre » : « Un titre de niveau 3 après le niveau 1 », avec « Saut de niveau : du
  niveau 1 au niveau 3 » ;
- dans « Ce que dit chaque lecteur », pour chaque lecteur, « Dits sans nom » : le bouton sans nom (par exemple
  « button », ou « Bouton » pour VoiceOver sur iPhone) ;
- le lien nommé « home » à la place de « Accueil », dans les mots des lecteurs ;
- la phrase longue témoin, en entier, jusqu'au mot « témoin ».

Si une faute posée n'est pas entendue, ne croyez pas ce que ce banc dit de vos pages : cherchez d'abord pourquoi.

## 4. Lancer sur vos pages

Faites une liste : un fichier dans `listes/`, une adresse par ligne. Les lignes qui commencent par `#` sont des
commentaires.

```
# listes/mon_site.txt
https://exemple.org/
https://exemple.org/contact
```

Envoyez-la sur GitHub (`git add`, `git commit`, `git push`), puis :

```
gh workflow run tous-les-lecteurs.yml --repo <votre compte>/bancs-lecteurs-ecran -f liste=listes/mon_site.txt -f lots='[1,2,3]' -f pas=400 -f fin='^(à propos|about us)$'
```

Les réglages :
- `liste` : votre fichier, depuis la racine du dépôt.
- `lots` : le nombre de machines par lecteur, qui se partagent la liste ; `[1,2,3]` en fait trois. JAWS tourne en mode
  de démonstration, 40 minutes par machine : pour une longue liste, ajoutez des machines.
- `pas` : le nombre d'éléments lus au plus sur chaque page. TalkBack s'arrête aussi au bout de la page, quand il dit
  « No next ».
- `fin` : le début du pied de page, en expression régulière ; la lecture s'y arrête, pour ne pas relire le même pied de
  page sur chaque page. Vide : jusqu'au bout.
  Avec NVDA et VoiceOver sur Mac, une expression qui a une majuscule respecte la casse (sans majuscule, elle l'ignore).
- `fin_tab` : la même chose pour la touche Tab (le premier lien du pied de page).
- `lecteurs` : `tous`, ou certains parmi `jaws`, `nvda`, `voiceover-mac`, `talkback` et `voiceover-ios`.

Réponse attendue : la même qu'à l'étape 3.

Seulement des pages publiques : les bancs n'entrent ni mot de passe ni code, et ne remplissent pas de formulaire.
Respectez les conditions d'utilisation des sites que vous faites lire.

## 5. Récupérer et déchiffrer les résultats

Le numéro de l'exécution est à la fin de son adresse : `…/actions/runs/<numéro>`. Quand l'exécution est finie :

```
./recuperer.sh <numéro> ~/cle_privee_resultats.pem resultats/
```

Réponse attendue : une ligne « déchiffré : banc-… » par artefact (un par lecteur et par machine), puis « N artefact(s)
déchiffré(s) dans resultats/ ». GitHub garde les artefacts 7 jours. Si la clé privée n'est pas la bonne, le
script s'arrête et le dit.

## 6. Mettre les mots côte à côte

```
python3 cote_a_cote.py resultats/ > rapport.md
```

Réponse attendue : à l'écran, une ligne par lecteur, avec son nombre de pages (par exemple « JAWS : 3 page(s) ») ; le
rapport dans `rapport.md`.

Le rapport, page par page :
- les titres, rapprochés d'un lecteur à l'autre, avec les différences : un niveau différent, un titre absent d'un
  relevé, un titre dit en plusieurs arrêts ; et les sauts de niveau ;
- puis, lecteur par lecteur, ses mots : les titres, les premiers appuis sur Tab, les éléments dits sans nom, les
  images, champs et cadres.

Le rapprochement est automatique : les textes sont comparés sans ponctuation, sans accents et sans les mots propres aux
lecteurs. C'est une piste, à vérifier dans les mots des lecteurs, cités tels quels. « Pas dans son relevé » veut dire que
le lecteur ne l'a pas dit, ou que sa lecture s'est arrêtée avant (pied de page, nombre d'éléments).

Sous le titre de chaque page, « Lue par » donne les lecteurs qui l'ont lue. « Pas lue par » : le lecteur a essayé, sans
réussir (pour l'iPhone, aucun de ses essais n'a été retenu). « Pas dans les résultats de » : ce lecteur n'a rien rendu
pour cette page, alors qu'il a lu d'autres pages (par exemple une machine en échec). Le résumé, en haut du rapport, le
redit page par page.

Le rapport contient ce que les lecteurs disent de vos pages : gardez-le où vous voulez, mais pas dans le dépôt public.

Pour vérifier `cote_a_cote.py` lui-même : `python3 -m unittest discover -s tests`. Réponse attendue : « OK ».

## Avertissements

- TalkBack est un logiciel libre (licence Apache 2.0). Le banc le compile avec une petite retouche, qui recopie ce qu'il
  dit et reçoit les gestes du banc. Ce TalkBack retouché ne doit jamais aller sur un vrai téléphone : n'importe quelle
  application pourrait le piloter. Chaque machine le compile elle-même, et il n'est jamais rangé dans un artefact.
- JAWS tourne en mode de démonstration, 40 minutes par machine. Le banc ne contourne jamais cette limite, et ne modifie
  pas JAWS. Vérifiez vous-même que les conditions de la licence de démonstration de JAWS vous permettent cet usage.
- VoiceOver sur iPhone tourne dans un iPhone simulé. Apple n'a pas confirmé que VoiceOver marche dans le simulateur.
  Le service d'Apple qui fait le relevé coupe les phrases à 64 caractères : le banc retrouve la phrase entière dans le
  journal de VoiceOver, et le rapport le signale. Le vrai iPhone de BrowserStack ne fait pas partie de la commande : ses
  minutes gratuites sont comptées, il se lance à part (voir `README.md`).
- Les lecteurs d'écran de ces bancs parlent anglais, sauf VoiceOver sur iPhone, qui parle français : leurs mots à eux
  (« heading », « link ») ne disent rien de la langue de vos pages.
- Un lien vide peut s'entendre comme s'il avait un nom : les lecteurs en tirent un de son adresse. Sur la page d'essai
  `site_1.html`, pour un lien vide vers `https://example.com/modele`, JAWS dit « Link modele », NVDA « link, modele »,
  VoiceOver sur Mac « link modele » et TalkBack « modele, link ». Le rapport ne compte pas ces liens parmi les « dits
  sans nom » : le code de la page reste la référence.

## Licence

Le code est sous EUPL 1.2 (`LICENSE`), les textes sous CC BY-SA 4.0 (`LICENCE-TEXTES.txt`) : voir `README.md`.

## Historique

- Version 0.1, 12 décembre 2026 : première version.
- Version 0.2, 12 décembre 2026 : réponses attendues vérifiées sur les exécutions 49003027976 et 49012189337 ; durées
  mesurées ; l'iPhone simulé qui rate une page, et comment le relancer seul ; les lignes « Pas lue par » et « Pas dans
  les résultats de » du rapport ; TalkBack qui s'arrête au bout de la page ; les liens vides que les lecteurs nomment
  d'après leur adresse.
