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
//
// Variables (passées par xcodebuild, préfixe TEST_RUNNER_) : ADRESSES, des adresses séparées par « | » ; PAS, le
// nombre de balayages au plus par page.
// Sortie : une pièce jointe de texte par page (et une capture d'écran), à extraire du résultat avec
// xcrun xcresulttool export attachments ; et chaque ligne dans le journal, après « BANC-VO ».
import XCTest
import XCUIAutomation

final class LireVoiceOverTests: XCTestCase {
    /// Ce que dit VoiceOver quand la fenêtre « VoiceOver Gestures » a son focus (exécution 48751015453). « OK Button »
    /// seul ne compte que sur l'application vide du banc, qui n'a pas de bouton OK.
    private func fenetreGestes(_ dit: String) -> Bool {
        dit.contains("VoiceOver Gestures") || dit.contains("To go Home") || dit == "OK Button"
    }

    /// Allume VoiceOver sur l'application vide du banc, l'appelle jusqu'à ce qu'il réponde, puis ferme la fenêtre
    /// « VoiceOver Gestures » si elle s'ouvre. Rend vrai si VoiceOver répond.
    @MainActor
    private func preparerVoiceOver(_ vo: XCUIVoiceOverService, _ lignes: inout [String]) -> Bool {
        let appli = XCUIApplication()
        appli.launch()
        sleep(2)
        lignes.append("=== service : allumé avant = \(vo.isEnabled) ; \(vo.debugDescription) ===")
        if !vo.isEnabled {
            do {
                try vo.enable()
            } catch {
                lignes.append("=== erreur du banc (enable) : \(error) ===")
            }
            sleep(4)
        }
        var repond = false
        for essai in 1...20 {
            do {
                let dit = try vo.moveForward().utterance
                lignes.append("réveil \(essai)\t\(dit)")
                repond = true
                break
            } catch {
                lignes.append("réveil \(essai)\t[erreur du banc (moveForward) : \(error)]")
                sleep(2)
            }
        }
        guard repond else {
            lignes.append("=== VoiceOver ne répond pas ===")
            return false
        }
        // La fenêtre « VoiceOver Gestures » s'ouvre quelques secondes après le démarrage de VoiceOver.
        sleep(5)
        for essai in 1...3 {
            var vu: [String] = []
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
            safari.open(url)
            _ = safari.wait(for: .runningForeground, timeout: 30)
            var affichee = safari.webViews.firstMatch.waitForExistence(timeout: 20)
            if !affichee {
                lignes.append("=== la page ne s'affiche pas : Safari la rouvre ===")
                safari.open(url)
                affichee = safari.webViews.firstMatch.waitForExistence(timeout: 20)
            }
            lignes.append("=== page affichée : \(affichee) ; VoiceOver allumé : \(vo.isEnabled) ===")
            sleep(4)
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
