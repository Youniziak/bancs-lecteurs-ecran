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

Sur la machine jetable de GitHub, la voix du banc devient la seule voix SAPI 5. Les autres sont retirées, après avoir
été notées dans `sortie/voix_retirees.txt`. Ainsi, JAWS ne peut pas en prendre une autre.

## Ce que fait une exécution

1. Construire la voix depuis son code (en 64 et 32 bits), puis l'inscrire dans Windows.
2. Essayer la voix seule, sans JAWS : Windows dit un texte posé exprès, qui doit arriver au serveur
   (`voix/essai_voix.py`). Si rien n'arrive, une carte son virtuelle est ajoutée (LABSN/sound-ci-helpers, qui installe
   le pilote gratuit VB-CABLE), puis l'essai recommence.
3. Télécharger JAWS 2026 hors ligne, depuis le site de son éditeur, et vérifier son empreinte (manifeste winget
   `FreedomScientific.JAWS.2026`).
4. Installer JAWS sans fenêtre (`/Type Silent /DisableExternalServices`).
5. `lire_jaws.py` démarre JAWS, ferme ses fenêtres de démarrage, choisit la synthèse SAPI 5. Puis il vérifie, avec un
   texte posé exprès (dit par l'interface officielle de JAWS pour les programmes, FSAPI), que le banc entend JAWS.
6. Pour chaque page : ce que JAWS dit au chargement, puis Flèche bas ligne par ligne, puis H (titre suivant), puis Tab.
   Ce sont de vraies touches de Windows (SendInput), comme celles d'un clavier.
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

## Historique

- 11 décembre 2026, version 0.1 : premier montage. Premier essai : la voix de Bocoup ne se construit pas (ATL absent).
- Version 0.2 : la voix du banc, écrite à neuf sans ATL ; elle se construit sur la machine de GitHub en 64 et 32 bits
  (Visual Studio 18, MSVC 14.52). L'inscription s'arrêtait sur une clé de voix (Remove-Item) : refaite avec reg.exe.
- Version 0.3 : le banc passe dans ce dépôt public ; résultats chiffrés. JAWS n'a pas encore tourné.
