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
// VoiceOver : le banc n'entendait plus que « OK Button ». Le banc allume donc VoiceOver d'abord sur son application
// vide, et ferme cette fenêtre avant de lire.
//
// Variables (passées par xcodebuild, préfixe TEST_RUNNER_) : ADRESSES, des adresses séparées par « | » ; PAS, le
// nombre de balayages au plus par page.
// Sortie : une pièce jointe de texte par page (et une capture d'écran), à extraire du résultat avec
// xcrun xcresulttool export attachments ; et chaque ligne dans le journal, après « BANC-VO ».
import XCTest
import XCUIAutomation

final class LireVoiceOverTests: XCTestCase {
    /// Le bouton OK de la fenêtre « VoiceOver Gestures », cherché seulement dans les processus du système (jamais dans
    /// Safari : un bouton « OK » d'une page web, celui d'une fenêtre de cookies par exemple, ne doit pas être touché).
    @MainActor
    private func fenetreVoiceOver() -> (ok: XCUIElement, ou: String)? {
        for id in ["com.apple.springboard", "com.apple.VoiceOverTouch", "com.apple.AccessibilityUIServer"] {
            let app = XCUIApplication(bundleIdentifier: id)
            guard app.state == .runningForeground || app.state == .runningBackground else { continue }
            let ok = app.buttons["OK"]
            guard ok.exists else { continue }
            let alerte = app.alerts.firstMatch
            let titre = app.staticTexts["VoiceOver Gestures"].exists
                || (alerte.exists && alerte.label.localizedCaseInsensitiveContains("VoiceOver"))
            if titre {
                return (ok, id)
            }
        }
        return nil
    }

    /// Ferme la fenêtre « VoiceOver Gestures » si elle est ouverte. D'abord VoiceOver allumé, par un double toucher
    /// (VoiceOver active alors l'élément qui a son focus : le bouton OK) ; sinon VoiceOver éteint, le temps d'un toucher
    /// sur OK. Chaque étape est notée. `attente` : secondes pendant lesquelles la fenêtre peut encore s'ouvrir.
    @MainActor
    private func fermerFenetreVoiceOver(_ vo: XCUIVoiceOverService, _ lignes: inout [String], attente: Int = 0) {
        var trouve = fenetreVoiceOver()
        var attendu = 0
        while trouve == nil && attendu < attente {
            sleep(2)
            attendu += 2
            trouve = fenetreVoiceOver()
        }
        guard var fenetre = trouve else {
            lignes.append("=== fenêtre « VoiceOver Gestures » : pas ouverte ===")
            return
        }
        for essai in 1...3 {
            if essai == 1 && vo.isEnabled {
                lignes.append("=== fenêtre « VoiceOver Gestures » ouverte (\(fenetre.ou)) : double toucher, VoiceOver allumé ===")
                fenetre.ok.doubleTap()
                sleep(3)
            } else {
                lignes.append("=== fenêtre toujours ouverte (\(fenetre.ou)) : VoiceOver éteint, toucher sur OK, VoiceOver rallumé (essai \(essai)) ===")
                do {
                    try vo.disable()
                } catch {
                    lignes.append("=== erreur du banc (disable) : \(error) ===")
                }
                sleep(2)
                if fenetre.ok.exists {
                    fenetre.ok.tap()
                }
                sleep(2)
                do {
                    try vo.enable()
                } catch {
                    lignes.append("=== erreur du banc (enable) : \(error) ===")
                }
                sleep(6)
            }
            guard let encore = fenetreVoiceOver() else {
                lignes.append("=== fenêtre « VoiceOver Gestures » fermée ===")
                return
            }
            fenetre = encore
        }
        lignes.append("=== la fenêtre « VoiceOver Gestures » reste ouverte ===")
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

        // VoiceOver s'allume d'abord sur l'application vide du banc : la fenêtre « VoiceOver Gestures » s'ouvre là, et un
        // toucher de trop n'y fait rien.
        var depart = ["=== départ : VoiceOver allumé sur l'application vide du banc ==="]
        XCUIApplication().launch()
        sleep(2)
        depart.append("=== service : allumé avant = \(vo.isEnabled) ; \(vo.debugDescription) ===")
        if !vo.isEnabled {
            do {
                try vo.enable()
            } catch {
                depart.append("=== erreur du banc (enable) : \(error) ===")
            }
        }
        fermerFenetreVoiceOver(vo, &depart, attente: 12)
        do {
            depart.append("0\t\(try vo.currentSpeech().utterance)")
        } catch {
            depart.append("0\t[erreur du banc (currentSpeech) : \(error)]")
        }
        garder(depart, "00")

        for (n, adresse) in adresses.enumerated() {
            guard let url = URL(string: adresse) else { continue }
            let numero = String(format: "%02d", n + 1)
            var lignes = ["=== voiceover-ios : \(adresse) : élément suivant (balayage vers la droite), \(pas) fois au plus ==="]
            safari.open(url)
            _ = safari.wait(for: .runningForeground, timeout: 30)
            sleep(6)
            lignes.append("=== service : allumé avant = \(vo.isEnabled) ; \(vo.debugDescription) ===")
            if !vo.isEnabled {
                do {
                    try vo.enable()
                } catch {
                    lignes.append("=== erreur du banc (enable) : \(error) ===")
                }
                sleep(6)
            }
            lignes.append("=== service : allumé après = \(vo.isEnabled) ===")
            fermerFenetreVoiceOver(vo, &lignes)
            do {
                lignes.append("0\t\(try vo.currentSpeech().utterance)")
            } catch {
                lignes.append("0\t[erreur du banc (currentSpeech) : \(error)]")
            }
            var avant = ""
            var pareil = 0
            var erreurs = 0
            for i in 1...max(pas, 1) {
                do {
                    let dit = try vo.moveForward().utterance
                    erreurs = 0
                    lignes.append("\(i)\t\(dit)")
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
