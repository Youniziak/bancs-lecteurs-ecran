# Banc JAWS

Ce banc fait lire des pages web par le vrai JAWS, sur une machine Windows de GitHub. Il relève par écrit, mot pour mot,
tout ce que JAWS dit.

## Comment le banc entend JAWS

On ne modifie pas JAWS : sa licence l'interdit, et ce ne serait plus le vrai JAWS.

JAWS sait parler avec les voix de Windows, par la synthèse « Microsoft Speech API version 5 » (SAPI 5). Le banc lui
donne une voix spéciale, « Voix du banc » (`voix/voix_banc.cpp`). Cette voix ne fait aucun son. Elle envoie chaque
texte reçu au petit serveur `voix/serveur_voix.js`, qui l'écrit dans `sortie/parole.jsonl`.

L'idée vient de la voix « Bocoup Automation Voice » du projet libre aria-at-automation-driver du W3C (licence MIT). La
voix du banc est écrite à neuf, sans ATL, avec le même format de messages : celle de Bocoup demande ATL, absent du
compilateur des machines de GitHub. Elle se construit en 64 et 32 bits (`voix/construire_voix.ps1`), puis s'inscrit
dans Windows (`voix/installer_voix.ps1`).

Sur la machine jetable de GitHub, la voix du banc devient la voix SAPI 5 par défaut. Le banc essaie aussi de retirer
les autres voix (`sortie/voix_retirees.txt`), mais Windows a refusé de retirer les siennes (David et Zira). Ce n'est
pas grave : seule la voix du banc écrit dans le canal du serveur. Un texte qui arrive au serveur a donc été dit par
elle.

JAWS 2026 donne souvent un mot par morceau de texte (« Avant », « le », « choix »…). La voix recolle les morceaux d'un
même appel, avec une espace entre deux : chaque message du serveur est une phrase de JAWS.

## Ce que fait une exécution

1. Construire la voix depuis son code (en 64 et 32 bits), puis l'inscrire dans Windows.
2. Ajouter une carte son virtuelle (LABSN/sound-ci-helpers, qui installe le pilote gratuit VB-CABLE). Sans carte son,
   Windows refuse de faire parler une voix SAPI 5 (erreur 0x8004503A), même une voix muette.
   Puis essayer la voix seule, sans JAWS : Windows dit un texte posé exprès, qui doit arriver au serveur
   (`voix/essai_voix.py`).
3. Télécharger JAWS 2026 hors ligne, depuis le site de son éditeur, et vérifier son empreinte (manifeste winget
   `FreedomScientific.JAWS.2026`).
4. Installer JAWS sans fenêtre (`/Type Silent /DisableExternalServices`).
5. `lire_jaws.py` règle d'abord le profil de voix « SAPI 5X 64 » dans les réglages de JAWS (`DEFAULT.JCF`). Il
   démarre JAWS par le shell de Windows, puis choisit « Continue to Run in 40 Minute Mode » dans la fenêtre
   d'activation. Il ne touche jamais la fenêtre principale de JAWS. Puis il vérifie, avec un texte posé exprès (dit par
   l'interface officielle de JAWS pour les programmes, FSAPI), que le banc entend JAWS.
6. Pour chaque page : elle s'ouvre comme pour une personne (Ctrl+L, l'adresse, Entrée), pour que le focus soit dans
   la page. Puis ce que JAWS dit au chargement, Flèche bas ligne par ligne, H (titre suivant), et Tab. Ce sont de
   vraies touches de Windows (SendInput), comme celles d'un clavier. Chrome ne propose pas de traduire les pages
   (règle d'entreprise « TranslateEnabled », sur la machine jetable seulement).
7. Tout est chiffré, puis gardé dans l'artefact de l'exécution (voir le README du dépôt).

## Le mode de démonstration

- Sans licence, JAWS tourne en mode de démonstration : 40 minutes, puis il faut redémarrer l'ordinateur.
- Le banc respecte cette limite : chaque exécution est une machine neuve, et la lecture s'arrête avant la fin des
  40 minutes (`MINUTES_JAWS`, 37 par défaut). Les pages qui restent sont marquées « pas lue ».
- Le banc ne contourne jamais cette limite, et ne touche pas au code de JAWS. Il ne distribue pas JAWS : il le
  télécharge chez son éditeur à chaque exécution.

## Sortie

Dans l'artefact chiffré : `journal_banc.txt`, les captures du démarrage, les réglages de JAWS avant et après le choix
de la voix, et un dossier par page (`jaws_chargement.txt`, `jaws_parcours.txt`, `jaws_titres.txt`,
`jaws_tabulation.txt`, `jaws_journal.jsonl`).

## Ce que le banc ne dit pas

- JAWS est installé en anglais : ses mots à lui (« heading level 2 », « link ») sont en anglais.
- La voix du banc annonce l'anglais et le français. Avec une vraie voix française, JAWS peut changer de langue en
  cours de page ; le texte dit ne change pas.
- Les touches sont envoyées par un programme. JAWS les traite comme un clavier, mais la frappe d'une personne n'est pas
  testée.
- La voix du banc ne fait pas de son : pour JAWS, chaque phrase est dite tout de suite. Le rythme de la parole n'est pas
  celui d'une vraie voix, par exemple pour la lecture continue de toute la page.
- JAWS remplace certains mots par leur prononciation avant de les donner à la voix (« Yootoob » pour YouTube, « Linked
  In » pour LinkedIn). Les relevés gardent ce que la voix a reçu.
- Quand le banc ferme une fenêtre de cookies par un clic, il fait ensuite Insertion+Échap, la commande de JAWS qui
  rafraîchit sa vue (JAWS répond « Screen updated »). Une personne ferme la fenêtre au clavier.

## Historique

- 11 décembre 2026, version 0.1 : premier montage. Premier essai : la voix de Bocoup ne se construit pas (ATL absent).
- Version 0.2 : la voix du banc, écrite à neuf sans ATL ; elle se construit sur la machine de GitHub en 64 et 32 bits
  (Visual Studio 18, MSVC 14.52). L'inscription s'arrêtait sur une clé de voix (Remove-Item) : refaite avec reg.exe.
- Version 0.3 : le banc passe dans ce dépôt public ; résultats chiffrés. JAWS n'a pas encore tourné.
- Version 0.4 : JAWS s'installe et démarre (exécutions 48747296219, 48749082148, 48751015255). Trois corrections :
  la carte son virtuelle avant l'essai de la voix ; JAWS démarré par le shell de Windows (il demande des droits
  particuliers, « uiAccess ») ; le banc ne clique plus dans la fenêtre principale de JAWS (il l'avait fermée).
  Le profil de voix « SAPI 5X 64 », réglé avant le démarrage, marche : le texte posé est arrivé, un mot par morceau.
  Le banc cherchait la phrase entière dans un seul morceau, et s'est arrêté à tort. Corrigé : les morceaux sont
  recollés, dans la voix et dans le banc.
- Version 0.5 : JAWS lit la page d'essai (exécution 48753286471). Il fait entendre les quatre fautes posées : « Unlabeled
  2 Button » (bouton sans nom) ; « Unlabeled graphic Graphic w AAA Cw AAAQABAAAC Ak QBA Ds equals » (lien-image sans
  texte : JAWS lit un bout du code de l'image) ; « same page link home additional content available » (le nom anglais
  « home » à la place d'« Accueil ») ; « heading level 3 Un titre de niveau 3 après le niveau 1 ». Le témoin :
  « Envoyer le message Button ». Trois défauts du banc, corrigés : la tabulation laissait le focus dans la barre
  d'adresse, et les pages suivantes n'étaient pas lues (les touches allaient à la barre d'adresse) ; la touche H
  tournait en rond (« wrapping to top ») ; Chrome proposait de traduire la page.
- Version 0.6 : premier échantillon de pages réelles, 21 pages publiques (exécution 48757268757, six machines, environ
  20 minutes de JAWS chacune). Une page s'est mal lue : JAWS avait le focus dans la fenêtre des cookies quand le banc
  l'a fermée, et ne disait plus que « blank ». Corrigé par Insertion+Échap ; la page relue s'est bien lue
  (48761547674). Les relevés de pages réelles sont chiffrés, et ne sont pas dans ce dépôt.
