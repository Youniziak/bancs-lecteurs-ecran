// Application vide : un test d'interface d'Xcode a besoin d'une application cible. Le banc lit les pages dans Safari.
import SwiftUI

@main
struct BancVOApp: App {
    var body: some Scene {
        WindowGroup {
            Text("Banc VoiceOver")
        }
    }
}
