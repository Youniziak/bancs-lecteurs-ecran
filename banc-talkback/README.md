# Banc TalkBack

TalkBack, le lecteur d'écran d'Android, lit une page dans Chrome, sur un Android 14 lancé dans une machine Linux de
GitHub (avec l'accélération matérielle). Le banc garde, mot pour mot, tout ce que TalkBack annonce.

## Pourquoi ce TalkBack est retouché

TalkBack est un logiciel libre de Google (licence Apache 2.0). Le banc le compile depuis son code source (commit
épinglé dans le workflow), avec une petite retouche, `talkback.patch` :

- tout ce que TalkBack veut dire part aussi dans le journal d'Android, étiquette `TBSPEAK` ;
- une entrée pour jouer un geste de TalkBack (`adb shell am broadcast -a fr.exylia.banc.GESTE --ei id 4` : 4 suivant,
  3 précédent, 1 haut, 2 bas, 17 toucher deux fois). Les gestes simulés sur l'écran (`input swipe`) et les touches
  n'atteignent pas TalkBack dans l'émulateur : cette entrée fait faire à TalkBack la même chose que pour un vrai geste,
  mais la reconnaissance du doigt sur l'écran n'est pas testée.

C'est l'exception à la règle du dépôt (« on ne modifie pas les lecteurs d'écran ») : la retouche ne change pas ce que
TalkBack dit, elle le recopie.

**Ce TalkBack retouché ne doit jamais aller sur un vrai téléphone** : n'importe quelle application pourrait le
piloter. C'est pourquoi chaque machine le compile elle-même : il n'est jamais rangé dans un artefact public.

## Lancer

Chaque envoi sur `main` qui touche le banc lui fait lire sa page d'essai, `demo/fautes.html`, avec ses fautes posées
exprès (un bouton sans nom, un lien-image sans texte, un lien nommé « home » en anglais, un titre de niveau 3 après le
niveau 1). À la main :

```
gh workflow run banc-talkback.yml --repo Youniziak/bancs-lecteurs-ecran -f adresse=https://… -f gestes=200
gh workflow run banc-talkback.yml --repo Youniziak/bancs-lecteurs-ecran -f liste=listes/essai.txt -f lots='[1]' -f gestes=60
```

Réponse attendue : une ligne qui commence par `https://github.com/Youniziak/bancs-lecteurs-ecran/actions/runs/`. Une
exécution sur les trois pages d'essai dure environ 12 minutes (exécutions 49012189337 et 49012191438, 12 décembre
2026) : la compilation de TalkBack et le démarrage d'Android en prennent la plus grande partie ; ensuite, environ 3
secondes par geste.

Avec une liste (`listes/…`, une adresse par ligne), chaque machine (`lots`) lit une page sur N ; `fin` (expression
de `grep -E`) arrête la lecture d'une page sur la phrase qui commence le pied de page. Sans `fin`, la lecture d'une
page s'arrête au bout de la page, quand TalkBack dit « No next » (pas dans les 3 premiers gestes), ou quand la même
phrase revient 5 fois de suite. Avant cet arrêt, TalkBack passait à la barre de Chrome et relisait la page jusqu'au
dernier geste (exécution 49003027976 : une douzaine de fois, 40 minutes).

## Résultats

Chiffrés, comme ceux des autres bancs : l'artefact `banc-talkback-resultats-chiffres-<n>` se rouvre avec
`dechiffrer.sh` et la clé privée. Dedans : `ce_que_dit_talkback.txt` (tout ce que TalkBack a dit, avec les marques du
banc, lignes `=== … ===`), un dossier par page avec `talkback.txt` quand il y a une liste, des captures d'écran, et le
journal complet d'Android.

TalkBack tourne en anglais : ses mots à lui (« button », « heading ») sont en anglais, le texte de la page reste en
français. Pour lire la dernière phrase utile, sauter ses conseils (« Double-tap to activate »).

## Pièges déjà rencontrés

- Dans un émulateur sans accélération, Android démarre en 18 minutes et Chrome plante : il faut l'accélération (KVM).
- Le mode multi-cœur de l'émulateur (`-qemu -accel tcg,thread=multi`) abîme Android : rester sur un seul cœur.
- `hide_error_dialogs` fait fermer directement l'application qui ne répond pas : ne pas l'activer.
- Un TalkBack de débogage est très lent : le banc le compile « non débogable » (`init.gradle`).
- Maven Central a refusé une adresse partagée (erreur 429) : le banc passe par le miroir public de Google. On ne force
  jamais un refus.
- Le Play Store, la traduction de Chrome et le tutoriel de TalkBack s'invitent : le banc les coupe ou les ferme.

## Licences

Le banc : EUPL 1.2, comme le dépôt. TalkBack : Apache 2.0 (Google), retouché par `talkback.patch`. La voix : eSpeak NG,
depuis F-Droid (GPL 3.0).

## Historique

- 30 octobre 2026 : premier banc, dans un dépôt privé.
- 12 décembre 2026 : rassemblé dans le dépôt public, avec une page d'essai neutre, des résultats chiffrés, et TalkBack
  compilé sur chaque machine (jamais dans un artefact public).
