// VoiceOver sur iOS lit des pages dans Safari, et le banc garde tout ce qu'il dit.
//
// Ce que le banc utilise : XCUIVoiceOverService, l'interface d'Apple pour piloter VoiceOver dans les tests d'interface
// (Xcode 27, iOS 27). enable() allume VoiceOver ; moveForward() passe à l'élément suivant, comme un balayage vers la
// droite, et rend ce que VoiceOver dit (utterance). VoiceOver n'est pas modifié.
// Apple n'a pas confirmé que VoiceOver marche dans le simulateur (questions-réponses de la WWDC 2026) : c'est ce que
// ce banc essaie d'abord.
// Premier essai : enable() passe, mais currentSpeech() répond « No speech available » (code 3). Le banc note donc
// maintenant l'état du service, attend plus longtemps, et essaie moveForward() même après une erreur.
// Troisième essai (exécution 48751015453) : VoiceOver parle dans le simulateur (« Safari Page d'essai du banc Niveau
// d’en-tête 1 »). Mais iOS ouvre alors la fenêtre « VoiceOver Gestures » (des conseils, et un bouton OK), qui garde
// VoiceOver : le banc n'entendait plus que « OK Button ».
// Quatrième essai (exécution 48754089565) : VoiceOver ne démarre qu'au premier appel du service, quelques secondes
// plus tard ; il a démarré pendant que Safari s'ouvrait, et Safari est resté sur sa page de démarrage. Interroger
// d'autres processus que SpringBoard arrête le test (« kAXErrorServerNotFound »).
// Le banc réveille donc VoiceOver d'abord sur son application vide, jusqu'à ce qu'il réponde, et y ferme la fenêtre
// « VoiceOver Gestures » ; puis il vérifie que chaque page est bien affichée avant de la lire.
// Cinquième essai (exécution 48757428802) : la fenêtre se ferme, les pages s'affichent, mais VoiceOver, allumé pendant
// que Safari ouvrait la page, reste dans la barre de Safari (« Tabs Button »). Allumé quand la page est déjà affichée,
// il commence par le haut de la page (troisième essai). Le banc éteint donc VoiceOver pendant que Safari ouvre chaque
// page, et le rallume ensuite.
// Sixième essai (exécution 48760129896) : VoiceOver lit la page d'essai et fait entendre les quatre fautes posées. Deux
// limites : le réveil fait déjà un pas, et le premier élément (le titre de niveau 1) manquait ; et les phrases
// s'arrêtent à 64 caractères (trois phrases différentes, toutes coupées à 64). Le banc fait donc un pas en arrière
// après le réveil.
// Huitième essai (exécution 48765343702) : la description complète de la réponse est coupée au même endroit, et sur une
// page, VoiceOver avait le focus mais aucun appel ne passait. Parades essayées : pour une phrase coupée, redemander la
// phrase par currentSpeech() ; garder le texte que Safari donne de la page (son arbre d'accessibilité), pour compléter
// en le disant ; et, quand VoiceOver ne répond pas, fermer Safari et rouvrir la page.
//
// Variables (passées par xcodebuild, préfixe TEST_RUNNER_) : ADRESSES, des adresses séparées par « | » ; PAS, le
// nombre de balayages au plus par page.
// Sortie : une pièce jointe de texte par page (et une capture d'écran), à extraire du résultat avec
// xcrun xcresulttool export attachments ; et chaque ligne dans le journal, après « BANC-VO ».
import XCTest
import XCUIAutomation

final class LireVoiceOverTests: XCTestCase {
    /// Ce que dit VoiceOver quand la fenêtre « VoiceOver Gestures » a son focus (exécution 48751015453). « OK Button »
    /// seul ne compte que sur l'application vide du banc, qui n'a pas de bouton OK (une page web peut en avoir un).
    private func fenetreGestes(_ dit: String) -> Bool {
        dit.contains("VoiceOver Gestures") || dit.contains("To go Home") || dit == "OK Button"
    }

    private func fenetreGestesSurUnePage(_ dit: String) -> Bool {
        dit.contains("VoiceOver Gestures") || dit.contains("To go Home")
    }

    /// Une phrase de VoiceOver pour le relevé. Une phrase de 64 caractères a sans doute été coupée par le service
    /// (exécutions 48760129896 et 48765343702) : le banc la redemande par currentSpeech(), sans déplacer le focus.
    @MainActor
    private func texte(_ sortie: XCUIVoiceOverService.Output, _ vo: XCUIVoiceOverService) -> String {
        let dit = sortie.utterance
        guard dit.count >= 64 else { return dit }
        do {
            let encore = try vo.currentSpeech().utterance
            return "\(dit)\t[64 caractères ; currentSpeech : « \(encore) », \(encore.count) caractères]"
        } catch {
            return "\(dit)\t[64 caractères ; currentSpeech : erreur \(error)]"
        }
    }

    /// Le texte de la page selon Safari (son arbre d'accessibilité, textes entiers), pris VoiceOver éteint. Il sert à
    /// compléter une phrase coupée : c'est ce que Safari donne, pas ce que dit VoiceOver.
    @MainActor
    private func garderArbreSafari(_ safari: XCUIApplication, _ numero: String) {
        let arbre = XCTAttachment(string: safari.webViews.firstMatch.debugDescription)
        arbre.name = "\(numero)_arbre_safari"
        arbre.lifetime = .keepAlways
        add(arbre)
    }

    /// Ouvre la page, VoiceOver éteint, et attend qu'elle soit affichée ; sinon Safari est fermé, puis la page rouverte
    /// (exécution 48765343702 : Safari ne répondait plus aux questions d'accessibilité, ni à VoiceOver).
    @MainActor
    private func ouvrirPage(_ url: URL, _ safari: XCUIApplication, _ vo: XCUIVoiceOverService, _ lignes: inout [String],
                            fermerSafari: Bool) -> Bool {
        if vo.isEnabled {
            do {
                try vo.disable()
            } catch {
                lignes.append("=== erreur du banc (disable) : \(error) ===")
            }
            sleep(2)
        }
        if fermerSafari {
            safari.terminate()
            sleep(2)
        }
        safari.open(url)
        _ = safari.wait(for: .runningForeground, timeout: 30)
        if pageAffichee(safari) {
            return true
        }
        lignes.append("=== la page ne s'affiche pas : Safari fermé, puis la page rouverte ===")
        safari.terminate()
        sleep(2)
        safari.open(url)
        _ = safari.wait(for: .runningForeground, timeout: 30)
        return pageAffichee(safari)
    }

    /// Allume VoiceOver s'il est éteint, puis l'appelle jusqu'à ce qu'il réponde (il ne démarre qu'au premier appel, et
    /// répond quelques secondes plus tard). Rend sa première phrase, ou nil.
    @MainActor
    private func reveiller(_ vo: XCUIVoiceOverService, _ lignes: inout [String]) -> XCUIVoiceOverService.Output? {
        if !vo.isEnabled {
            do {
                try vo.enable()
            } catch {
                lignes.append("=== erreur du banc (enable) : \(error) ===")
            }
            sleep(3)
        }
        for essai in 1...24 {
            do {
                return try vo.moveForward()
            } catch {
                lignes.append("réveil \(essai)\t[erreur du banc (moveForward) : \(error)]")
                if essai % 6 == 0 {
                    // Exécution 48763020916 : VoiceOver tournait, mais aucun appel ne passait. Éteint puis rallumé.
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

    /// La page est-elle affichée dans Safari ? Une vue web avec du texte (VoiceOver éteint : les questions au test
    /// d'interface marchent normalement).
    @MainActor
    private func pageAffichee(_ safari: XCUIApplication) -> Bool {
        let web = safari.webViews.firstMatch
        return web.waitForExistence(timeout: 20) && web.staticTexts.firstMatch.waitForExistence(timeout: 10)
    }

    /// Allume VoiceOver sur l'application vide du banc, l'appelle jusqu'à ce qu'il réponde, puis ferme la fenêtre
    /// « VoiceOver Gestures » si elle s'ouvre. Rend vrai si VoiceOver répond.
    @MainActor
    private func preparerVoiceOver(_ vo: XCUIVoiceOverService, _ lignes: inout [String]) -> Bool {
        let appli = XCUIApplication()
        appli.launch()
        sleep(2)
        lignes.append("=== service : allumé avant = \(vo.isEnabled) ; \(vo.debugDescription) ===")
        guard let sortie = reveiller(vo, &lignes) else {
            lignes.append("=== VoiceOver ne répond pas ===")
            return false
        }
        let premiere = sortie.utterance
        lignes.append("réveil\t\(premiere)")
        // La fenêtre « VoiceOver Gestures » s'ouvre quelques secondes après le démarrage de VoiceOver.
        sleep(5)
        for essai in 1...3 {
            var vu: [String] = essai == 1 ? [premiere] : []
            for _ in 1...3 {
                if let dit = try? vo.moveForward().utterance {
                    vu.append(dit)
                    lignes.append("après le réveil\t\(dit)")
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

    @MainActor
    func testLireLesPages() throws {
        let env = ProcessInfo.processInfo.environment
        let adresses = (env["ADRESSES"] ?? "").split(separator: "|").map(String.init).filter { !$0.isEmpty }
        let pas = Int(env["PAS"] ?? "") ?? 60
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
            let numero = String(format: "%02d", n + 1)
            var lignes = ["=== voiceover-ios : \(adresse) : élément suivant (balayage vers la droite), \(pas) fois au plus ==="]
            var reveil: XCUIVoiceOverService.Output? = nil
            var arbrePris = false
            for tentative in 1...2 {
                let affichee = ouvrirPage(url, safari, vo, &lignes, fermerSafari: tentative > 1)
                lignes.append("=== essai \(tentative) : page affichée : \(affichee) ; VoiceOver rallumé maintenant ===")
                if affichee && !arbrePris {
                    garderArbreSafari(safari, numero)
                    arbrePris = true
                }
                sleep(2)
                reveil = reveiller(vo, &lignes)
                if reveil != nil {
                    break
                }
                lignes.append("=== VoiceOver ne répond pas (essai \(tentative)) ===")
            }
            guard let sortie = reveil else {
                garder(lignes, numero)
                continue
            }
            // Le réveil a déjà fait un pas : un pas en arrière rend l'élément qui avait le focus (le haut de la page).
            var k = 0
            if let retour = try? vo.moveBackward() {
                k += 1
                lignes.append("\(k)\t\(texte(retour, vo))\t(pas en arrière, après le réveil)")
                _ = try? vo.moveForward()
            }
            k += 1
            lignes.append("\(k)\t\(texte(sortie, vo))")
            if fenetreGestesSurUnePage(sortie.utterance) {
                lignes.append("=== la fenêtre « VoiceOver Gestures » est revenue ===")
            }
            var avant = sortie.utterance
            var pareil = 0
            var erreurs = 0
            for i in (k + 1)...max(pas, k + 1) {
                do {
                    let reponse = try vo.moveForward()
                    let dit = reponse.utterance
                    erreurs = 0
                    lignes.append("\(i)\t\(texte(reponse, vo))")
                    if dit == "Page Menu Button" || (dit.hasPrefix("Address ") && dit.contains("Text field")) {
                        lignes.append("=== arrêt du banc : VoiceOver passe à la barre de Safari, fin de la page ===")
                        break
                    }
                    pareil = dit == avant ? pareil + 1 : 0
                    avant = dit
                    if pareil >= 4 {
                        lignes.append("=== arrêt du banc : la même phrase revient, bout de la page ===")
                        break
                    }
                } catch {
                    erreurs += 1
                    lignes.append("\(i)\t[erreur du banc (moveForward) : \(error)]")
                    if erreurs >= 5 {
                        lignes.append("=== arrêt du banc : cinq erreurs de suite ===")
                        break
                    }
                    sleep(2)
                }
            }
            garder(lignes, numero)
        }
        if vo.isEnabled {
            try? vo.disable()
        }
    }
}
