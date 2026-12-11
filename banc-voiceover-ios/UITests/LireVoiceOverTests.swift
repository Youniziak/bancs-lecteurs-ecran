// VoiceOver sur iOS lit des pages dans Safari, et le banc garde tout ce qu'il dit.
//
// Ce que le banc utilise : XCUIVoiceOverService, l'interface d'Apple pour piloter VoiceOver dans les tests d'interface
// (Xcode 27, iOS 27). enable() allume VoiceOver ; moveForward() passe à l'élément suivant, comme un balayage vers la
// droite, et rend ce que VoiceOver dit (utterance). VoiceOver n'est pas modifié.
// Apple n'a pas confirmé que VoiceOver marche dans le simulateur (questions-réponses de la WWDC 2026) : c'est ce que
// ce banc essaie d'abord.
// Premier essai : enable() passe, mais currentSpeech() répond « No speech available » (code 3). Le banc note donc
// maintenant l'état du service, attend plus longtemps, et essaie moveForward() même après une erreur.
//
// Variables (passées par xcodebuild, préfixe TEST_RUNNER_) : ADRESSES, des adresses séparées par « | » ; PAS, le
// nombre de balayages au plus par page.
// Sortie : une pièce jointe de texte par page (et une capture d'écran), à extraire du résultat avec
// xcrun xcresulttool export attachments ; et chaque ligne dans le journal, après « BANC-VO ».
import XCTest
import XCUIAutomation

final class LireVoiceOverTests: XCTestCase {
    @MainActor
    func testLireLesPages() throws {
        let env = ProcessInfo.processInfo.environment
        let adresses = (env["ADRESSES"] ?? "").split(separator: "|").map(String.init).filter { !$0.isEmpty }
        let pas = Int(env["PAS"] ?? "") ?? 60
        XCTAssertFalse(adresses.isEmpty, "aucune adresse à lire (variable TEST_RUNNER_ADRESSES)")
        let vo = XCUIDevice.shared.voiceOverService
        let safari = XCUIApplication(bundleIdentifier: "com.apple.mobilesafari")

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
        if vo.isEnabled {
            try? vo.disable()
        }
    }
}
