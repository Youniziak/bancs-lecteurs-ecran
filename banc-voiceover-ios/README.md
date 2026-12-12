# Banc VoiceOver sur iOS

Ce banc essaie de faire lire des pages web par le vrai VoiceOver d'iOS, dans Safari, sur un iPhone simulé. Il relève
par écrit, mot pour mot, ce que VoiceOver dit.

## La piste

On ne modifie pas VoiceOver : il n'est pas libre, et ce ne serait plus le vrai VoiceOver.

Depuis Xcode 27 et iOS 27, Apple donne une interface pour piloter VoiceOver dans les tests d'interface :
`XCUIVoiceOverService` (cadre XCUIAutomation). `enable()` allume VoiceOver. `moveForward()` passe à l'élément suivant,
comme un balayage vers la droite, et rend ce que VoiceOver dit (`utterance`, par exemple « Add Favorites, button »).

Ce qui n'est pas sûr : Apple dit que cette interface sert à tester VoiceOver « sur votre appareil iOS depuis un Mac ».
Pour le simulateur, l'équipe d'Apple a seulement dit, aux questions-réponses de la WWDC 2026 : « à ma connaissance,
ça devrait marcher dans le simulateur ». Ce banc essaie d'abord ça. Une piste n'est pas un résultat.

## Ce que fait une exécution

1. Une machine macOS de GitHub, image Xcode 27 (étiquette `xcode-27`, processeur Apple).
2. XcodeGen (licence MIT) fabrique un petit projet Xcode : une application vide, et le test
   `UITests/LireVoiceOverTests.swift`.
3. Un iPhone simulé démarre, avec le dernier iOS installé (`simulateur.py`).
4. Les pages d'essai (`demo/`, avec des fautes posées exprès, `essai_cookies.html`, un bandeau de cookies posé
   exprès, et `essai_formulaire.html`, sept champs obligatoires ou non) sont servies sur la machine.
5. Le test ouvre chaque page dans Safari, refuse les cookies (le test touche « Non merci », pas VoiceOver, comme sur le
   Mac), rouvre la page, remonte en haut, et fait jusqu'à `PAS` balayages vers la droite, ou s'arrête au début du pied
   de page (`fin`). Chaque phrase est gardée, avec son heure et une capture d'écran.
6. Tout est chiffré, puis gardé dans l'artefact de l'exécution (voir le README du dépôt). Le journal public ne montre
   ce que dit VoiceOver que pour les pages d'essai.

## Lancer le banc

Chaque envoi sur `main` qui touche le banc lance la lecture des pages d'essai.

À la main :

```
gh workflow run banc-voiceover-ios.yml --repo Youniziak/bancs-lecteurs-ecran -f adresses='https://www.okeenea.com/|https://webzine.okeenea.com/'
```

Réponse attendue : une ligne qui commence par `https://github.com/Youniziak/bancs-lecteurs-ecran/actions/runs/`.

Une liste du dépôt, lue par quatre machines en même temps (chacune lit une page sur quatre), arrêtée au début du pied
de page :

```
gh workflow run banc-voiceover-ios.yml --repo Youniziak/bancs-lecteurs-ecran -f liste=listes/blogs_echantillon_vo.txt -f lots='[1,2,3,4]' -f pas=800 -f fin='on vous répond|blog published by'
```

Même réponse attendue.

Les résultats sont dans un artefact chiffré par machine, `banc-voiceover-ios-resultats-chiffres-1`, `-2`… :
`retenus.txt` (l'essai gardé pour chaque page), les journaux de xcodebuild, `pieces/` (un texte et une capture par page
et par essai), et `complet/` (les relevés où les phrases coupées sont complétées par le journal de VoiceOver).

## Sur un vrai iPhone, chez BrowserStack (essai)

Le simulateur n'est pas un vrai iPhone. `banc-voiceover-ios-browserstack.yml` lance le même test sur un vrai iPhone en
iOS 27, chez BrowserStack (App Automate, tests XCUITest). On ne se sert pas du VoiceOver payant de BrowserStack : c'est
l'outil d'Apple, dans notre test, qui pilote VoiceOver, comme dans le simulateur.

1. La machine macOS de GitHub fabrique l'application vide et le test pour un vrai iPhone, sans les signer. BrowserStack
   les signe avec son propre profil.
2. Chez BrowserStack, xcodebuild ne passe pas les variables `TEST_RUNNER_`. Le workflow écrit donc les réglages
   (adresses, `PAS`, `FIN`) dans `UITests/banc_config.json`, rangé dans le test avant sa fabrication. Le test le lit
   quand `ADRESSES` manque.
3. Les pages d'essai sont servies sur la machine de GitHub. L'iPhone les joint par le tunnel « BrowserStack Local », à
   l'adresse `bs-local.com:8765` (sur iOS, `localhost` ne passe pas par le tunnel).
4. `browserstack.py` envoie l'application et le test, lance la lecture, attend la fin, puis rapatrie le paquet de
   résultats (`.xcresult`, avec les relevés et les captures) et les journaux. Si le paquet manque,
   `browserstack.py releves` tire les relevés des lignes `BANC-VO` du journal d'exécution.
5. Tout est chiffré comme pour le simulateur, dans l'artefact `banc-voiceover-ios-browserstack-resultats-chiffres`.

Il se lance seulement à la main : le plan gratuit donne 100 minutes d'iPhone. Il faut les secrets
`BROWSERSTACK_USERNAME` et `BROWSERSTACK_ACCESS_KEY` dans le dépôt, mis par Kévin. Ils ne sont jamais écrits dans le
journal. `browserstack.py` ne les envoie qu'à l'API de BrowserStack, jamais au serveur d'une redirection.

```
gh workflow run banc-voiceover-ios-browserstack.yml --repo Youniziak/bancs-lecteurs-ecran
```

Sans réglage, il lit la page d'essai des fautes, la page des champs obligatoires, puis la page de la newsletter du
webzine. Réponse attendue : une ligne qui commence par `https://github.com/Youniziak/bancs-lecteurs-ecran/actions/runs/`.

Essai de `browserstack.py` sans BrowserStack, avec un faux serveur sur la machine :

```
python3 -I essai_browserstack.py
```

Dernière ligne attendue : « essai de browserstack.py : 10 sur 10 ».

Ce que le premier essai a montré (exécution 48937151129, un iPhone 16 en iOS 27.2) :

- BrowserStack accepte l'application et le test sans signature, et les signe.
- Safari et VoiceOver marchent sur leur iPhone. Un balayage prend une demi-seconde, comme dans le simulateur (0,51 et
  0,52 seconde sur la page de la newsletter) : trois pages en 3 minutes, sans iPhone simulé à démarrer.
- Le journal de VoiceOver (ses demandes de parole) ne sort pas de leurs iPhone : le journal rapatrié ne garde que notre
  application et quelques services. Une phrase coupée à 64 caractères reste donc coupée. Le projet vofocus signale
  aussi cette coupure sur un vrai iPhone, en iOS 27.2.1 et 27.3.
- Les mots de VoiceOver sur la page sont en français ; ses consignes et les boutons de Safari restent en anglais.
- Toutes les pages sont lues dans une seule session : une page lue dans l'état « répétitions » n'est pas encore relue.

## Limites

- Seul le balayage vers la droite est piloté : pas de rotor (titres, liens), pas de double-tape.
- Le plus souvent un iOS simulé. Même sur le vrai iPhone de BrowserStack, la voix n'est pas écoutée et les gestes ne
  sont pas faits avec un doigt : le banc relève le texte que VoiceOver dit.

## Historique

- 11 décembre 2026, version 0.1 : premier montage. Premier essai, 3 minutes 45 : la machine `xcode-27` existe bien.
  Elle a macOS 27.0.1, Xcode 27.1, et des iPhone simulés en iOS 27.0, 27.1 et 27.2 (plus un iOS 27.2 réservé à
  l'« iPhone Duo », pliable). XcodeGen fabrique le projet. Le test n'a pas été lancé : le serveur des pages d'essai ne
  répondait pas sur localhost:8000. Corrigé (127.0.0.1:8765, journal du serveur affiché s'il ne répond pas) ;
  `simulateur.py` ne garde que les iOS ordinaires.
- Version 0.2 : le banc passe dans ce dépôt public ; résultats chiffrés. VoiceOver d'iOS n'a pas encore été piloté :
  on ne sait pas encore s'il marche dans le simulateur.
- Version 0.3 : VoiceOver parle dans l'iPhone simulé (iOS 27.2, exécution 48751015453). Sur la page d'essai, il a
  dit « Safari Page d'essai du banc Niveau d’en-tête 1 ». VoiceOver est bien dans l'iOS simulé (`VoiceOverTouch.app`).
  Mais iOS ouvre alors la fenêtre « VoiceOver Gestures », avec un bouton OK, qui garde VoiceOver : ensuite, le banc
  n'entendait plus que « OK Button ». Le banc allume maintenant VoiceOver sur son application vide, et ferme cette
  fenêtre avant de lire. La page d'essai a aussi une phrase longue : une phrase de VoiceOver s'arrêtait à 64
  caractères (« … until you f »), à vérifier.
- Version 0.4 : essai raté (exécution 48754089565), mais instructif. VoiceOver ne démarre qu'au premier appel du
  service, quelques secondes plus tard (le processus `VoiceOverTouch` apparaît à ce moment-là). Il a démarré pendant
  que Safari s'ouvrait, et Safari est resté sur sa page de démarrage. La fenêtre « VoiceOver Gestures » ne s'est pas
  ouverte. Chercher cette fenêtre dans d'autres processus que SpringBoard a arrêté le test (« kAXErrorServerNotFound »).
  Le banc réveille maintenant VoiceOver sur son application vide, jusqu'à ce qu'il réponde ; il reconnaît la fenêtre
  à ce que dit VoiceOver, et vérifie que chaque page est affichée (sinon, Safari la rouvre une fois).
- Version 0.5 : la fenêtre « VoiceOver Gestures » se ferme (exécution 48757428802 : « VoiceOver Gestures », puis
  double toucher sur OK, puis « Banc VoiceOver »), et les pages s'affichent. Mais VoiceOver, allumé pendant que Safari
  ouvrait la page, est resté dans la barre de Safari (« Tabs Button »). Le banc éteint maintenant VoiceOver pendant que
  Safari ouvre chaque page, puis le rallume : au troisième essai, allumé sur une page déjà affichée, il avait commencé
  par le haut de la page. Fin de la page : quand VoiceOver passe à la barre de Safari (« Page Menu Button »).
- Version 0.6 : VoiceOver lit la page d'essai dans l'iPhone simulé (exécution 48760129896). Il fait entendre les
  quatre fautes posées : « Bouton » (bouton sans nom), « Lien interne » (lien-image sans texte), « home Lien interne »
  (nom anglais), « Un titre de niveau 3 après le niveau 1 Niveau d’en-tête 3 » ; le témoin : « Envoyer le message
  Bouton ». Deux limites : le titre de niveau 1 manquait (le réveil de VoiceOver fait déjà un pas : le banc revient
  maintenant d'un pas) ; les phrases s'arrêtent à 64 caractères (« Une phrase longue, écrite exprès pour vérifier que
  le banc garde »). Le banc note maintenant la description complète de la réponse du service pour ces phrases.
- Version 0.7 : essai raté (exécution 48763020916). Le processus de VoiceOver tournait, mais aucun des 20 appels n'est
  passé (« Failed to send moveForward command »), sans fenêtre ni focus à l'écran. Le démarrage de VoiceOver n'est donc
  pas toujours le même. Le banc éteint et rallume maintenant VoiceOver toutes les 6 erreurs (24 essais au plus).
  Essai suivant (exécution 48765343702) : la deuxième page d'essai est lue en entier, premier élément compris
  (« Notre offre Lien interne Principal, navigation, Repère »). Sur la première page, VoiceOver avait bien le focus sur
  le titre (capture d'écran), mais aucun des 24 appels n'est passé, même en l'éteignant et le rallumant ; la
  vérification de l'affichage a aussi répondu « non » à tort. La coupure à 64 caractères est confirmée : la
  description complète de la réponse est coupée au même endroit. État : le banc marche, mais pas à chaque fois.
- Version 0.8 : parades essayées (11 décembre 2026, à la demande de Kévin). Pour les phrases coupées : redemander la
  phrase par `currentSpeech()` ; garder le journal du système de l'iPhone simulé pendant la lecture
  (`sortie/journal_systeme.txt`, chiffré), pour y chercher la phrase entière ; garder le texte que Safari donne de la
  page (`NN_arbre_safari`), pour compléter une phrase coupée en disant que c'est Safari, pas VoiceOver. Pour les
  ratés : quand VoiceOver ne répond pas, Safari est fermé et la page rouverte (deux essais par page).
- Version 0.9 : résultat des parades (exécution 48769163993). Les deux pages d'essai sont lues en entier, premier titre
  compris (« Page d'essai du banc Niveau d’en-tête 1 »), mais en 13 minutes : VoiceOver éteint et rallumé à chaque page
  ne répond souvent plus. `currentSpeech()` coupe au même endroit. Le journal du système, lui, contient la phrase
  entière : VoiceOver (processus `vot`) écrit le texte de chaque élément où il se place (« Will set element »). Le banc
  garde maintenant seulement ce journal-là (`sortie/journal_voiceover.ndjson`), note l'heure de chaque ligne, et
  `completer.py` ajoute le texte entier à côté de chaque phrase coupée, en disant qu'il vient du journal de VoiceOver.
  Ce n'est pas la phrase prononcée en entier : les mots que VoiceOver ajoute (« Bouton »…) n'y sont pas. VoiceOver
  reste allumé d'une page à l'autre ; après l'ouverture d'une page, le banc remonte en haut (élément précédent, jusqu'à
  ce que VoiceOver ne bouge plus).
- Version 1.0 : essai suivant raté au départ (exécution 48773513962) : VoiceOver tournait et se plaçait bien (son
  journal le montre), mais aucun appel du service n'est passé, même en l'éteignant et le rallumant. Sur six essais
  récents, le départ a raté deux fois. Le workflow refait donc le test après un redémarrage de l'iPhone simulé, trois
  fois au plus, quand VoiceOver ne répond pas au départ (le projet vofocus dit que seul un redémarrage répare ce défaut).
  Exécution 48776195565 : départ réussi du premier coup, puis le test s'est arrêté en voulant fermer Safari, qui ne
  tournait pas (« does not have a process ID », en fait dès l'ouverture de la première page, VoiceOver allumé) :
  Safari est maintenant lancé avant d'y ouvrir une page, et fermé seulement s'il tourne.
  Exécution 48778325838 : départ réussi ; la deuxième page lue en entier, du haut (remontée de 3 pas) jusqu'à la barre
  de Safari, en 15 secondes. La première page ne s'est pas affichée : Safari, tout juste lancé, est resté sur sa page
  de démarrage, et VoiceOver l'a lue. Le texte entier recollé marche de bout en bout : « Customize your wallpaper and
  sections that appear when creating », coupé par le service, est complété par le journal de VoiceOver (« … creating
  new tabs. ») ; une ligne dont le journal ne donne que « (null) » est marquée « à vérifier ». La page est maintenant
  redemandée à Safari déjà ouvert avant de le relancer.
  Exécution 48780870392 : départ réussi, puis Safari n'a pas pu se lancer du tout (« does not have a process ID », au
  lancement même).

État le 11 décembre 2026 au soir : la parade des phrases coupées marche (journal de VoiceOver, `completer.py`). La
lecture, elle, n'est pas fiable : sur les cinq derniers essais, une fois les deux pages d'essai lues, une fois une
seule, trois fois aucune (VoiceOver muet au service, ou Safari qui ne se lance pas ou reste sur sa page de
démarrage). Pistes suivantes : une exécution du test par page, avec un iPhone simulé redémarré à chaque fois ; Xcode
27.2 s'il arrive sur la machine de GitHub (le projet vofocus dit que la coupure à 64 caractères et le défaut de
VoiceOver éteint puis rallumé sont corrigés avec iOS 27.2 ; le banc a déjà iOS 27.2, mais avec Xcode 27.1 : la
correction est peut-être du côté d'Xcode, ce n'est pas vérifié) ; un vrai iPhone relié à un Mac, l'usage prévu par
Apple.

- Version 1.1 : `lire_pages.sh` lance le test page par page (`xcodebuild test-without-building`, construit une seule
  fois), et refait l'essai d'une page, iPhone simulé redémarré, tant qu'elle n'est pas lue (4 essais au plus). Une page
  est « lue » quand elle s'est affichée, que VoiceOver a répondu, et qu'au moins trois lignes ont été lues (essayé sur
  des journaux posés exprès et sur un vrai journal). Chaque essai garde ses pièces ; `retenus.txt` dit quel essai est
  gardé pour chaque page.
  Premier résultat (exécution 48788646837) : les deux pages d'essai lues en entier, la première du premier coup, la
  deuxième au deuxième essai. La page aux fautes posées, mot pour mot : « Page d'essai du banc Niveau d’en-tête 1 »,
  « Un paragraphe en français, pour commencer. », « Bouton », « Lien interne », « home Lien interne », « Un titre de
  niveau 3 après le niveau 1 Niveau d’en-tête 3 », « Envoyer le message Bouton », la phrase longue (coupée par le
  service, complétée par le journal de VoiceOver jusqu'à « … finit par le mot témoin. »), « Fin de la page d'essai. ».
  Durée : environ 20 minutes pour les deux pages, construction comprise (un essai prend 5 à 7 minutes).
- Version 1.2 : plusieurs machines en même temps. Le workflow lit une liste du dépôt (`liste`). `lots` dit combien de
  machines : avec `[1,2,3,4]`, la machine 1 lit les pages 1, 5, 9, la machine 2 les pages 2, 6, 10, et ainsi de suite.
  Chaque page garde son numéro dans la liste, et chaque machine son artefact chiffré. `fin`, une expression régulière,
  arrête la lecture au début du pied de page, comme pour les autres lecteurs d'écran.
  Les cookies sont refusés par le test, puis la page est rouverte : VoiceOver part ainsi du haut de la page, comme sur
  les autres pages. Si le bouton est encore là après un toucher, le test le touche deux fois (le toucher du test passe
  peut-être par VoiceOver, ce n'est pas vérifié). Le relevé dit lequel a servi.
  Une page compte comme lue seulement si la lecture est partie du haut de la page (remontée jusqu'à 1 000 pas) et s'est
  arrêtée pour une bonne raison : la barre de Safari, le pied de page, ou le nombre de balayages prévu. La même phrase
  qui revient, ou cinq erreurs de suite, font refaire l'essai.
  Essayé ici avant l'envoi : `lire_pages.sh` avec des outils factices à la place de xcrun et xcodebuild (pages choisies
  par chaque machine, numéros, fin passée au test, et neuf sortes de lecture, bonnes ou ratées, toutes reconnues) ; la
  page d'essai des cookies dans Chromium (bandeau au bout de 3 secondes, refus gardé, page rouverte sans bandeau). Le
  test Swift ne se construit que sur la machine de GitHub : l'envoi lance les trois pages d'essai.
  Premier lancement sur quatre machines (exécution 48797577239) : arrêté avant la première page, « mapfile: command
  not found ». Le script tourne avec le bash de macOS, une version ancienne (3.2), et mes essais ici avaient un bash
  récent. La liste devient maintenant une ligne d'adresses séparées par « | », lue comme les pages d'essai. Le test
  Swift, lui, s'est construit sans erreur.
  Résultat sur les pages d'essai (exécution 48797542545) : les trois pages lues, la deuxième au deuxième essai. Sur la
  page du bandeau, un toucher du test sur « Non merci » n'a pas fermé le bandeau, deux touchers l'ont fermé : le toucher
  du test passe très probablement par VoiceOver. Puis la page a été rouverte et lue depuis son titre, sans le bandeau.
  Sur les 11 pages des blogs (exécutions 48799400616 et 48800573361), voir les résultats dans le dépôt privé.

- Version 1.3 : un défaut est apparu avec la version 1.2. Après un redémarrage de l'iPhone simulé, VoiceOver répète
  souvent le texte de chaque élément (« NOTRE SOCIÉTÉ NOTRE SOCIÉTÉ », « Contact Contact Lien interne fin, Principal,
  navigation ») et perd le niveau des titres : il dit « En-tête » seul, ou prend le premier nombre du titre pour son
  niveau (« 7. Prenez des photos Niveau d’en-tête 7 », alors que le Mac dit « heading level 3 »). Le journal de
  VoiceOver montre un seul passage par élément : c'est la parole qui se répète. Compte du 11 décembre : jamais sur un
  premier essai sans redémarrage ; 6 lectures sur 9 après un redémarrage.
  Piste essayée : le réglage VoiceOver de l'iPhone simulé était allumé au moment du redémarrage, donc VoiceOver
  démarrait de lui-même avec l'iPhone, avant le test. `lire_pages.sh` éteint maintenant ce réglage avant l'arrêt, et le
  rallume après le démarrage, comme au premier essai ; il note aussi les services VoiceOver qui tournent juste après le
  redémarrage (`processus_redemarrage.txt`). L'envoi relance les trois pages d'essai, dont deux lues après un
  redémarrage : on saura si la piste est la bonne.
  Résultat : la piste ne suffit pas. La relance de la machine 1 (exécution 48800573361) a lu l'accueil du webzine dans
  cet état dès le premier essai, sans aucun redémarrage. Compte du 11 décembre, sur 16 lectures : 1 premier essai sur 5
  dans cet état, et 6 lectures sur 11 faites après un redémarrage. La cause reste inconnue.

- Version 1.4 : le banc reconnaît l'état « répétitions » (`etat_voiceover.py`, essayé sur les 16 lectures du
  11 décembre : les 7 dans cet état et les 9 normales sont bien reconnues). Une page lue dans cet état ne compte pas
  comme lue, et l'essai est refait. Les essais passent de 4 à 6 par page. Le journal public dit seulement le compte
  (phrases, répétées, titres sans niveau), jamais les phrases. Essayé ici avec les outils factices : une lecture dans
  cet état est refaite, puis gardée au deuxième essai.
  Résultat sur les pages d'essai (exécution 48814505271) : les trois lues dans l'état normal ; la piste du redémarrage
  était déjà écartée (exécution 48808313317 : après un redémarrage avec le réglage éteint, les pages 2 et 3 restaient
  dans l'état « répétitions », et le service VoiceOver n'était pas lancé juste après le redémarrage).
  Résultat sur les 11 pages des blogs : les 5 pages lues dans l'état « répétitions » ont été relues dans l'état normal
  (exécutions 48814536515, 48817551961 et 48822597631). La machine 1 de 48814536515 n'a jamais reçu de machine de
  GitHub (« The job was not acquired by Runner of type hosted even after multiple attempts ») : ses pages ont été
  relancées. Les 11 pages ont maintenant une lecture reconnue normale ; les résultats sont dans le dépôt privé.
  Compte du 11 décembre, d'après le détecteur, sur 29 lectures complètes : 2 dans l'état « répétitions » sur 10
  premiers essais sans redémarrage, 10 sur 19 après un redémarrage. Le détecteur en a manqué au moins une (voir 1.5).

- Version 1.5, essai : retrouver la phrase entière, avec les mots de VoiceOver. Les titres longs perdent leur niveau
  (« Niveau d'en-tête 2 ») à la coupure à 64 caractères, et le journal « Will set element » ne donne que le texte de
  l'élément. `JOURNAL_LARGE=1` garde tout le journal de VoiceOver (processus vot, toutes catégories) et celui des
  processus de la voix de synthèse, pour chercher si la phrase entière y est écrite. Essayé sur les pages d'essai
  seulement (le journal est bien plus gros), avec un titre témoin de niveau 2 de plus de 64 caractères ajouté à la page
  des cookies.
  Résultat (exécution 48822990908) : la phrase entière est dans le journal. Avant de parler, VoiceOver (processus vot,
  catégorie VOTCommon) écrit sa demande de parole (« SEND req », « OutputRequest »), morceau par morceau : le texte de
  l'élément, puis ce qu'il y ajoute, le rôle par exemple. Les 51 phrases relevées sur les trois pages d'essai y sont
  toutes, en entier, à moins de 2,5 secondes de leur relevé. Les 7 phrases coupées à 64 caractères aussi :
  par exemple la phrase longue de 127 caractères, jusqu'à « … finit par le mot témoin. ». Le titre témoin long n'a
  pas été lu dans l'état normal : aux deux lectures de la page des cookies, VoiceOver était dans l'état « répétitions ».
  Le journal montre aussi cet état. D'habitude, VoiceOver n'ajoute rien après un texte (« Un paragraphe en français,
  pour commencer. ») et ajoute le niveau après un titre (« Un titre de niveau 3 après le niveau 1 Niveau d’en-tête
  3 »). Dans l'état « répétitions », il ajoute le texte une deuxième fois (« Fin de la page d'essai des cookies. Fin de
  la page d'essai des cookies. »), et « En-tête » sans niveau après un titre. À la deuxième lecture de la page des
  cookies, l'état a commencé au milieu : le titre de niveau 1 avait son niveau, les éléments suivants étaient répétés.
  Le détecteur a pourtant gardé cette lecture : les répétitions étaient cachées derrière la coupure à 64 caractères.
  Le journal entier fait 109 Mo pour les six essais : le banc ne gardera que les demandes de parole.

- Version 1.6 : le banc garde aussi les demandes de parole de VoiceOver (catégorie VOTCommon, « OutputRequest »).
  `completer.py` ajoute à chaque phrase coupée la phrase entière (« phrase entière, d'après la demande de parole de
  VoiceOver »), et ne se sert du texte de l'élément (« Will set element ») que si la demande manque. La demande retenue
  est la dernière faite avant l'heure du relevé, jamais après : celle d'après est déjà celle de l'élément suivant.
  `etat_voiceover.py` juge sur les phrases entières : une répétition ne se cache plus derrière la coupure.
  Essayé ici sur les relevés de l'essai 1.5 : les deux lectures de la page des cookies sont reconnues dans l'état
  « répétitions », y compris celle gardée à tort, et les deux autres pages restent normales. Sans journal, tous les
  relevés du 11 décembre gardent le verdict de la version 1.4 (65 fichiers comparés). L'envoi relance les pages d'essai.
  Résultat (exécution 48834196212) : les trois pages d'essai lues. Toutes les phrases coupées sont retrouvées en entier
  dans les demandes de parole, déjà au moment où le banc décide si la page est lue. La page des cookies, lue d'abord
  dans l'état « répétitions », est reconnue comme telle et relue. À la relecture, le titre témoin long revient avec
  son niveau : « Un titre de niveau deux, écrit exprès assez long pour dépasser la coupure à soixante-quatre
  caractères Niveau d’en-tête 2 ». Le résultat chiffré fait 0,8 Mo, contre 10,5 Mo avec tout le journal.
  Sur les 11 pages des blogs (exécution 48839622894, quatre machines) : les 11 lues ; dans les lectures gardées, 846
  phrases coupées sur 847 retrouvées en entier (après la correction ci-dessous) ; la dernière n'est ni dans les
  demandes de parole, ni parmi les éléments du journal. Deux pages ont demandé six essais : l'état « répétitions » est
  reconnu et l'essai refait.
  Correction après cette exécution : `completer.py` sautait toute phrase commençant par un crochet, pour ne pas
  compléter les erreurs du banc (« [erreur du banc … ] »). Or VoiceOver peut dire une telle phrase (« [INFOGRAPHIC],
  article NEVER MISS THE LATEST NEWS ABOUT THE SMAR », coupée). Il ne saute plus que les erreurs du banc. Essayé ici :
  cette phrase est complétée, une erreur du banc ne l'est pas ; l'ancienne version ne complétait pas la phrase.
- Version 1.7, essai : le banc sur un vrai iPhone, chez BrowserStack (App Automate), avec leur plan gratuit (100
  minutes, sans carte bancaire). Nouveaux : `banc-voiceover-ios-browserstack.yml` (seulement à la main),
  `browserstack.py` (bibliothèque standard de Python), `essai_browserstack.py`, et la page d'essai
  `essai_formulaire.html` : sept champs, de A à G, pour la piste de WebKit sur « Données non valides » (voir le
  commentaire de la page). Le test lit ses réglages dans `banc_config.json` quand xcodebuild ne les passe pas. La page
  des champs obligatoires est aussi lue dans le simulateur, à chaque envoi : on pourra comparer.
  Essayé ici, avec un faux serveur : 10 contrôles sur 10. Fautes posées exprès, et trouvées : les identifiants écrits
  en clair et le champ du fichier mal nommé (7 sur 9, avec la première version de l'essai) ; les identifiants renvoyés
  au serveur d'une redirection, ce que ferait la bibliothèque standard de Python seule (8 sur 10). Le chiffrement du
  nouveau workflow, joué ici, se déchiffre avec `dechiffrer.sh`. Pas encore essayé chez BrowserStack.
  Résultat (exécution 48937151129, un iPhone 16 en iOS 27.2, 179 secondes chez BrowserStack) : la page des fautes posées
  donne les mêmes phrases que le simulateur le 11 décembre (exécution 48788646837) : « Page d'essai du banc Niveau
  d’en-tête 1 », « Bouton », « Lien interne », « home Lien interne », « Un titre de niveau 3 après le niveau 1 Niveau
  d’en-tête 3 », « Envoyer le message Bouton » ; la phrase longue est coupée à 64 caractères. Page des champs
  obligatoires : « A, adresse, required Champ de texte Requis Données non valides D » et « E, texte, comme le site Champ
  de texte Requis Données non valide » ; ni B (aria-required seul) ni D (facultatif) n'ont « Données non valides ». La
  piste de WebKit se vérifie donc sur un vrai iPhone pour A et E. Pour C, F et G, la fin de la phrase est coupée. La
  page de la newsletter du webzine est lue jusqu'au pied de page, mais dans l'état « répétitions » (14 phrases répétées
  sur 30, 3 titres sans niveau) : cet état n'est pas propre au simulateur.
  Page des champs obligatoires, version 2 : le nom de chaque champ n'est plus qu'une lettre, et une phrase avant le
  champ dit ce qu'il porte, pour que la phrase de VoiceOver tienne en 64 caractères.
  Résultat de la version 2 (exécution 48938432479, 90 secondes chez BrowserStack) : les sept champs donnent ce que le
  code de WebKit laissait attendre. « A Champ de texte Requis Données non valides Double tap to edit. », « B Champ de
  texte Requis Double tap to edit. », « C Champ de texte Requis Double tap to edit. », « D Champ de texte Double tap to
  edit. », « E Champ de texte Requis Données non valides Double tap to edit. », « F pas-une-adresse Champ de texte
  Données non valides Double tap », « G Case à cocher unchecked Requis Données non valides Double tap » (ces deux
  dernières coupées à 64 caractères, après l'annonce).
  Page des champs obligatoires, version 3 : le champ H, la valeur fausse de F avec aria-invalid="false". D'après le code
  de WebKit, aria-invalid="false" coupe aussi l'annonce d'une vraie erreur. Vérifié dans le simulateur (exécution
  48939732671) : « H pas-une-adresse Champ de texte Double tap to edit. », sans « Données non valides ». Les champs A à G
  y donnent les mêmes phrases que sur le vrai iPhone, mot pour mot.
- Version 1.8, 12 décembre 2026 : le premier élément d'une page pouvait manquer à la lecture. Sur la déclaration
  d'accessibilité d'okeenea.com, VoiceOver ne disait jamais le lien « Aller au contenu » (3 lectures sur 3, exécutions
  48951648018 et 48953892412) : la lecture commençait par « Web page loaded » ou « Collapsed », puis le logo.
  Pour trouver la cause, six pages d'essai, chacune avec une façon de cacher le lien d'évitement
  (`essai_evitement_*.html`, servies par le workflow) :
  caché à gauche (`left: -9999px`, comme okeenea.com), par découpe (comme le webzine), au-dessus, à gauche au milieu de
  la page, et ajouté par un script au chargement (à gauche, puis par découpe), comme sur okeenea.com. VoiceOver les lit
  toutes, par exemple « A, lien caché à gauche Lien interne » et « A, lien ajouté par un script, caché à gauche Lien
  interne ». Mais la page cachée à gauche, relue quand Safari avait dû la redemander (exécution 48959926576), a donné
  « Web page loaded », puis « B, lien visible Lien » : le lien A manquait. La cause est donc le banc, pas le site ni
  VoiceOver : après un chargement, VoiceOver redit « Web page loaded » alors que son curseur est déjà sur le premier
  élément, et le banc passait au deuxième. Correction dans `LireVoiceOverTests.swift` : après la remontée, un pas en
  avant puis un pas en arrière font redire le premier élément ; une ligne « === haut relu … === » le signale dans la
  lecture. Si le haut était déjà un élément, rien ne change. Les 53 lectures gardées avant ce jour (Outils-) commencent
  toutes par un élément, sauf celle de la déclaration d'okeenea.com.
  Version 1.8.1 : dans l'état « répétitions », VoiceOver redit le même premier élément autrement (« Page d'essai du
  banc En-tête » au lieu de « Page d'essai du banc Niveau d’en-tête 1 », ou la phrase deux fois). La version 1.8 le
  prenait pour un autre élément : la ligne « haut relu » apparaissait à tort (essai habituel, exécution 48963131795,
  arrêtée au bout de 90 minutes par la limite de GitHub, après 3 pages sur 4 : 11 essais, dont 5 pour la page des
  fautes, à cause de l'état « répétitions » ; les 3 lectures gardées sont normales, sans « haut relu »). Le haut n'est
  plus remplacé que si les deux phrases ne commencent pas pareil (10 premiers caractères). Règle essayée ici sur les 7
  cas vus ce jour : 7 sur 7 ; la règle de la 1.8 : 4 sur 7.
  Vérifié (exécution 48971887239, trois pages, lectures gardées toutes normales) : déclaration d'okeenea.com, « === haut
  relu : « Web page loaded » … === », puis « Aller au contenu Lien interne » en premier ; page des fautes, « Page d'essai
  du banc Niveau d’en-tête 1 » en premier, sans « haut relu », y compris dans l'essai en état « répétitions » ; page
  du lien caché à gauche, « A, lien caché à gauche Lien interne » en premier, sans « haut relu ». Dans un essai en état
  « répétitions » de cette page, la remontée s'était arrêtée sur « B, lien visible Lien » : le pas en avant et en arrière
  a retrouvé A, qui aurait manqué avec la version 1.7.
