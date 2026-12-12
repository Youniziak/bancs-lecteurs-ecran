// VoiceOver sur iOS lit des pages dans Safari, et le banc garde tout ce qu'il dit.
//
// Ce que le banc utilise : XCUIVoiceOverService, l'interface d'Apple pour piloter VoiceOver dans les tests d'interface
// (Xcode 27, iOS 27). enable() allume VoiceOver ; moveForward() passe à l'élément suivant, comme un balayage vers la
// droite, et rend ce que VoiceOver dit (utterance). VoiceOver n'est pas modifié.
//
// Ce que les essais ont appris (11 décembre 2026, détail dans le README) :
// - VoiceOver parle dans l'iPhone simulé (iOS 27.2). Il ne démarre qu'au premier appel du service, quelques secondes
//   plus tard : le banc l'appelle jusqu'à ce qu'il réponde, sur son application vide.
// - Au premier démarrage, iOS ouvre la fenêtre « VoiceOver Gestures », qui garde VoiceOver : le banc la reconnaît à ce
//   que dit VoiceOver, et la ferme par un double toucher sur OK.
// - Interroger d'autres processus que SpringBoard arrête le test (« kAXErrorServerNotFound »).
// - Le service coupe chaque phrase à 64 caractères. VoiceOver écrit, lui, le texte entier de chaque élément où il se
//   place dans le journal du système (« Will set element ») : le workflow garde ce journal, et completer.py le recolle
//   à côté de chaque phrase coupée. Pour ça, chaque ligne du relevé porte son heure (temps universel).
// - Éteindre puis rallumer VoiceOver le rend souvent muet au service (exécutions 48763020916 et 48769163993 ; le
//   projet vofocus signale le même défaut). Le banc garde donc VoiceOver allumé d'une page à l'autre ; après
//   l'ouverture d'une page, il remonte en haut (élément précédent, jusqu'à ce que VoiceOver ne bouge plus).
//
// - L'outil rate encore souvent, au hasard. lire_pages.sh lance donc le test page par page, et le refait après un
//   redémarrage de l'iPhone simulé tant que la page n'est pas lue : le test lui-même essaie moins longtemps.
//
// Variables (passées par xcodebuild, préfixe TEST_RUNNER_) : ADRESSES, des adresses séparées par « | » ; PAS, le
// nombre de balayages au plus par page ; NUMERO, le numéro de la première page (1 par défaut) ; FIN, une expression
// régulière (sans tenir compte des majuscules) : la lecture s'arrête à la première phrase qui la contient, le début du
// pied de page, comme pour les autres lecteurs d'écran. Les cookies sont refusés par le test, pas par VoiceOver, comme
// sur le Mac ; la page est ensuite rouverte, sans le bandeau.
// Sur un vrai iPhone, chez BrowserStack, xcodebuild ne passe pas ces variables : le workflow écrit alors les mêmes
// réglages dans UITests/banc_config.json avant la construction, et le test les lit s'il n'a pas de variable ADRESSES.
// Sortie : une pièce jointe de texte par page (et une capture d'écran), à extraire du résultat avec
// xcrun xcresulttool export attachments ; et chaque ligne dans le journal, après « BANC-VO ».
import XCTest
import XCUIAutomation

final class LireVoiceOverTests: XCTestCase {
    private let horloge: DateFormatter = {
        let f = DateFormatter()
        f.locale = Locale(identifier: "en_US_POSIX")
        f.timeZone = TimeZone(identifier: "UTC")
        f.dateFormat = "yyyy-MM-dd HH:mm:ss.SSS"
        return f
    }()

    /// L'heure, en temps universel, pour recoller le relevé au journal de VoiceOver.
    private func maintenant() -> String {
        horloge.string(from: Date())
    }

    /// Ce que dit VoiceOver quand la fenêtre « VoiceOver Gestures » a son focus (exécution 48751015453). « OK Button »
    /// seul ne compte que sur l'application vide du banc, qui n'a pas de bouton OK (une page web peut en avoir un).
    private func fenetreGestes(_ dit: String) -> Bool {
        dit.contains("VoiceOver Gestures") || dit.contains("To go Home") || dit == "OK Button"
    }

    /// Appelle VoiceOver (un pas en avant, ou en arrière) jusqu'à ce qu'il réponde. Toutes les 6 erreurs, il est éteint
    /// puis rallumé, en dernier recours. Rend sa réponse, ou nil.
    @MainActor
    private func appeler(_ vo: XCUIVoiceOverService, _ lignes: inout [String], enArriere: Bool = false,
                         essais: Int = 12) -> XCUIVoiceOverService.Output? {
        if !vo.isEnabled {
            do {
                try vo.enable()
            } catch {
                lignes.append("=== erreur du banc (enable) : \(error) ===")
            }
            sleep(3)
        }
        for essai in 1...max(essais, 1) {
            do {
                return try enArriere ? vo.moveBackward() : vo.moveForward()
            } catch {
                lignes.append("réveil \(essai)\t[erreur du banc (\(enArriere ? "moveBackward" : "moveForward")) : \(error)]")
                if essai % 6 == 0 {
                    lignes.append("=== VoiceOver ne répond pas : éteint, puis rallumé ===")
                    try? vo.disable()
                    sleep(3)
                    try? vo.enable()
                    sleep(4)
                } else {
                    sleep(2)
                }
            }
        }
        return nil
    }

    /// La page est-elle affichée dans Safari ? Une vue web avec du texte.
    @MainActor
    private func pageAffichee(_ safari: XCUIApplication) -> Bool {
        let web = safari.webViews.firstMatch
        return web.waitForExistence(timeout: 20) && web.staticTexts.firstMatch.waitForExistence(timeout: 10)
    }

    /// Ouvre la page et attend qu'elle soit affichée ; sinon Safari est fermé, puis la page rouverte (exécution
    /// 48765343702 : Safari ne répondait plus aux questions d'accessibilité, ni à VoiceOver).
    @MainActor
    private func ouvrirPage(_ url: URL, _ safari: XCUIApplication, _ lignes: inout [String]) -> Bool {
        // Safari doit tourner avant open(url) : sinon le test s'arrête (« Application 'com.apple.mobilesafari' does not
        // have a process ID », exécution 48776195565, VoiceOver allumé).
        if !(safari.state == .runningForeground || safari.state == .runningBackground
             || safari.state == .runningBackgroundSuspended) {
            safari.launch()
            _ = safari.wait(for: .runningForeground, timeout: 30)
            sleep(3)
        }
        safari.open(url)
        _ = safari.wait(for: .runningForeground, timeout: 30)
        if pageAffichee(safari) {
            return true
        }
        // Safari tout juste lancé reste parfois sur sa page de démarrage (exécution 48778325838, VoiceOver allumé) :
        // la page est redemandée, Safari ouvert.
        lignes.append("=== la page ne s'affiche pas : redemandée à Safari ===")
        safari.open(url)
        _ = safari.wait(for: .runningForeground, timeout: 30)
        if pageAffichee(safari) {
            return true
        }
        // Fermer Safari seulement s'il tourne : sinon le test s'arrête (« does not have a process ID », exécution
        // 48776195565). Puis Safari est relancé, et la page rouverte.
        lignes.append("=== la page ne s'affiche pas (Safari : état \(safari.state.rawValue)) : Safari relancé, puis la page rouverte ===")
        if safari.state == .runningForeground || safari.state == .runningBackground
            || safari.state == .runningBackgroundSuspended {
            safari.terminate()
            sleep(2)
        }
        safari.launch()
        _ = safari.wait(for: .runningForeground, timeout: 30)
        safari.open(url)
        _ = safari.wait(for: .runningForeground, timeout: 30)
        return pageAffichee(safari)
    }

    /// Allume VoiceOver sur l'application vide du banc, l'appelle jusqu'à ce qu'il réponde, puis ferme la fenêtre
    /// « VoiceOver Gestures » si elle s'ouvre. Rend vrai si VoiceOver répond.
    @MainActor
    private func preparerVoiceOver(_ vo: XCUIVoiceOverService, _ lignes: inout [String]) -> Bool {
        let appli = XCUIApplication()
        appli.launch()
        sleep(2)
        lignes.append("=== service : allumé avant = \(vo.isEnabled) ; \(vo.debugDescription) ===")
        guard let sortie = appeler(vo, &lignes) else {
            lignes.append("=== VoiceOver ne répond pas ===")
            return false
        }
        let premiere = sortie.utterance
        lignes.append("réveil\t\(maintenant())\t\(premiere)")
        // La fenêtre « VoiceOver Gestures » s'ouvre quelques secondes après le démarrage de VoiceOver.
        sleep(5)
        for essai in 1...3 {
            var vu: [String] = essai == 1 ? [premiere] : []
            for _ in 1...3 {
                if let dit = try? vo.moveForward().utterance {
                    vu.append(dit)
                    lignes.append("après le réveil\t\(maintenant())\t\(dit)")
                }
                sleep(1)
            }
            guard vu.contains(where: fenetreGestes) else {
                lignes.append("=== fenêtre « VoiceOver Gestures » : pas là ===")
                return true
            }
            // VoiceOver allumé, un double toucher active l'élément qui a son focus : ici, le bouton OK.
            let ok = XCUIApplication(bundleIdentifier: "com.apple.springboard").buttons["OK"]
            if ok.exists {
                lignes.append("=== fenêtre « VoiceOver Gestures » : double toucher sur son bouton OK (SpringBoard), essai \(essai) ===")
                ok.doubleTap()
            } else {
                lignes.append("=== fenêtre « VoiceOver Gestures » : double toucher là où est son bouton OK, essai \(essai) ===")
                appli.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.74)).doubleTap()
            }
            sleep(3)
        }
        lignes.append("=== la fenêtre « VoiceOver Gestures » reste ouverte ===")
        return true
    }

    /// Refuse les cookies comme sur le Mac : le test touche le bouton (« Non merci » d'Axeptio sur les sites d'Okeenea),
    /// pas VoiceOver. Le bandeau peut s'ouvrir quelques secondes après la page (exécution 48603432373, sur le Mac) : le
    /// banc l'attend jusqu'à 12 secondes. Le toucher du test va-t-il droit au bouton, ou passe-t-il par VoiceOver, qui ne
    /// fait alors que s'y placer ? Ce n'est pas vérifié (le projet vofocus note que le test ne peut pas faire un vrai
    /// double toucher de VoiceOver) : si le bouton est encore là, le banc le touche deux fois, le geste qui active
    /// l'élément où VoiceOver est placé. Rend vrai si le bandeau est fermé, et ce qui a été fait, pour le relevé.
    @MainActor
    private func refuserCookies(_ safari: XCUIApplication) -> (ferme: Bool, texte: String) {
        let web = safari.webViews.firstMatch
        for (k, motif) in ["Non merci", "Tout refuser", "Refuser tout", "Reject all"].enumerated() {
            let bouton = web.buttons.matching(NSPredicate(format: "label CONTAINS[c] %@", motif)).firstMatch
            guard bouton.waitForExistence(timeout: k == 0 ? 12 : 1) else { continue }
            bouton.tap()
            sleep(3)
            if !bouton.exists {
                return (true, "« \(motif) » touché une fois : bandeau fermé")
            }
            if bouton.isHittable {
                bouton.doubleTap()
                sleep(3)
            }
            let ferme = !bouton.exists
            return (ferme, "« \(motif) » touché une fois, puis deux fois : bandeau \(ferme ? "fermé" : "encore là")")
        }
        return (false, "rien à refuser")
    }

    @MainActor
    private func garder(_ lignes: [String], _ numero: String) {
        let capture = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        capture.name = "\(numero)_capture"
        capture.lifetime = .keepAlways
        add(capture)
        let texte = XCTAttachment(string: lignes.joined(separator: "\n") + "\n")
        texte.name = "\(numero)_voiceover_ios"
        texte.lifetime = .keepAlways
        add(texte)
        for l in lignes {
            print("BANC-VO\t\(numero)\t\(l)")
        }
    }

    /// Les réglages de la lecture : les variables passées par xcodebuild (iPhone simulé) ; sinon, le fichier
    /// banc_config.json rangé dans le test au moment de la construction (vrai iPhone, chez BrowserStack).
    private func reglages() -> [String: String] {
        var r = ProcessInfo.processInfo.environment
        guard (r["ADRESSES"] ?? "").isEmpty,
              let url = Bundle(for: LireVoiceOverTests.self).url(forResource: "banc_config", withExtension: "json"),
              let donnees = try? Data(contentsOf: url),
              let objet = try? JSONSerialization.jsonObject(with: donnees) as? [String: String] else {
            return r
        }
        for (cle, valeur) in objet {
            r[cle] = valeur
        }
        return r
    }

    @MainActor
    func testLireLesPages() throws {
        let env = reglages()
        let adresses = (env["ADRESSES"] ?? "").split(separator: "|").map(String.init).filter { !$0.isEmpty }
        let pas = Int(env["PAS"] ?? "") ?? 60
        let premier = Int(env["NUMERO"] ?? "") ?? 1
        var fin: NSRegularExpression? = nil
        if let motif = env["FIN"], !motif.isEmpty {
            fin = try? NSRegularExpression(pattern: motif, options: [.caseInsensitive])
        }
        XCTAssertFalse(adresses.isEmpty, "aucune adresse à lire (variable TEST_RUNNER_ADRESSES)")
        let vo = XCUIDevice.shared.voiceOverService
        let safari = XCUIApplication(bundleIdentifier: "com.apple.mobilesafari")

        var depart = ["=== départ : VoiceOver réveillé sur l'application vide du banc ==="]
        let pret = preparerVoiceOver(vo, &depart)
        garder(depart, "00")
        guard pret else {
            return
        }

        for (n, adresse) in adresses.enumerated() {
            guard let url = URL(string: adresse) else { continue }
            let numero = String(format: "%02d", premier + n)
            var lignes = ["=== voiceover-ios : \(adresse) : élément suivant (balayage vers la droite), \(pas) fois au plus ===",
                          "=== colonnes : numéro, heure (temps universel), ce que dit VoiceOver ==="]
            var affichee = ouvrirPage(url, safari, &lignes)
            if affichee {
                let cookies = refuserCookies(safari)
                lignes.append("=== cookies : \(cookies.texte) ===")
                if cookies.ferme {
                    // Le choix est gardé par le site : la page rouverte n'a plus le bandeau, et VoiceOver part du même
                    // endroit que sur les autres pages (le toucher a pu le placer sur le bouton, en bas de la page).
                    lignes.append("=== page rouverte, sans le bandeau des cookies ===")
                    affichee = ouvrirPage(url, safari, &lignes)
                }
            }
            lignes.append("=== page affichée : \(affichee) ; VoiceOver reste allumé ===")
            sleep(3)
            // Remonter en haut de la page : élément précédent, jusqu'à ce que VoiceOver ne bouge plus. Une page longue
            // peut demander des centaines de pas ; si le haut n'est pas trouvé, la lecture est gardée mais marquée, et
            // lire_pages.sh refait l'essai (une page lue à partir du milieu ne compte pas).
            guard var haut = appeler(vo, &lignes, enArriere: true) else {
                lignes.append("=== VoiceOver ne répond pas ===")
                garder(lignes, numero)
                continue
            }
            var heureHaut = maintenant()
            var remontee = 1
            var memes = 0
            var ratees = 0
            while remontee < 1000 && memes < 2 && ratees < 3 {
                guard let r = try? vo.moveBackward() else {
                    ratees += 1
                    sleep(2)
                    continue
                }
                ratees = 0
                remontee += 1
                if r.utterance == haut.utterance {
                    memes += 1
                } else {
                    memes = 0
                    haut = r
                    heureHaut = maintenant()
                }
            }
            if memes < 2 {
                lignes.append("=== remontée : \(remontee) pas en arrière, haut de la page pas trouvé ===")
            } else {
                lignes.append("=== remontée : \(remontee) pas en arrière ===")
            }
            // Le haut trouvé n'est pas toujours un élément. Après un chargement, VoiceOver peut redire « Web page loaded »
            // (ou un état, « Collapsed ») alors que son curseur est déjà sur le premier élément : le banc passait alors au
            // deuxième, et le premier n'était jamais écrit. Vu le 12 décembre 2026 : le lien « Aller au contenu »
            // d'okeenea.com (3 lectures sur 3), et le lien caché de essai_evitement_gauche.html quand Safari avait dû
            // redemander la page (exécution 48959926576), alors qu'il est lu sinon. Un pas en avant, puis un pas en
            // arrière, font redire le premier élément ; si le haut était déjà un élément, rien ne change.
            // Version 1.8.1 : dans l'état « répétitions », VoiceOver redit le même élément autrement (« Page d'essai du
            // banc En-tête » au lieu de « … Niveau d’en-tête 1 », ou la phrase deux fois) : ce n'est pas un autre
            // élément. Le haut n'est remplacé que si les deux phrases ne commencent pas pareil (10 premiers caractères).
            let debut = { (t: String) -> String in String(t.prefix(10)).lowercased() }
            if let pasAvant = try? vo.moveForward(), let retour = try? vo.moveBackward(),
               retour.utterance != pasAvant.utterance, debut(retour.utterance) != debut(haut.utterance) {
                lignes.append("=== haut relu : « \(haut.utterance) » n'était pas le premier élément ; un pas en avant, puis un en arrière ===")
                haut = retour
                heureHaut = maintenant()
            }
            lignes.append("1\t\(heureHaut)\t\(haut.utterance)")
            var avant = haut.utterance
            var pareil = 0
            var erreurs = 0
            var arrete = false
            for i in 2...max(pas, 2) {
                do {
                    let dit = try vo.moveForward().utterance
                    erreurs = 0
                    lignes.append("\(i)\t\(maintenant())\t\(dit)")
                    if dit == "Page Menu Button" || dit.hasPrefix("Page Menu Button")
                        || (dit.hasPrefix("Address ") && dit.contains("Text field")) {
                        lignes.append("=== arrêt du banc : VoiceOver passe à la barre de Safari, fin de la page ===")
                        arrete = true
                        break
                    }
                    if let fin = fin, fin.firstMatch(in: dit, range: NSRange(dit.startIndex..., in: dit)) != nil {
                        lignes.append("=== arrêt du banc : début du pied de page ===")
                        arrete = true
                        break
                    }
                    pareil = dit == avant ? pareil + 1 : 0
                    avant = dit
                    if pareil >= 4 {
                        lignes.append("=== arrêt du banc : la même phrase revient, bout de la page ===")
                        arrete = true
                        break
                    }
                } catch {
                    erreurs += 1
                    lignes.append("\(i)\t\(maintenant())\t[erreur du banc (moveForward) : \(error)]")
                    if erreurs >= 5 {
                        lignes.append("=== arrêt du banc : cinq erreurs de suite ===")
                        arrete = true
                        break
                    }
                    sleep(2)
                }
            }
            if !arrete {
                lignes.append("=== arrêt du banc : \(pas) balayages, le nombre prévu ===")
            }
            garder(lignes, numero)
        }
        if vo.isEnabled {
            try? vo.disable()
        }
    }
}
