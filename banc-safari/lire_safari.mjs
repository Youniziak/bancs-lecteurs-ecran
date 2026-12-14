// Banc Safari, premier essai : VoiceOver lit une page à nous dans le vrai Safari, sur une machine macOS de GitHub.
// Pas de Playwright : Safari ouvre la page (open -a Safari), puis VoiceOver entre dans la page comme le fait
// navigateToWebContent() de @guidepup/playwright 0.21.0 : l'Item Chooser, « web content », puis interact.
// Réussi si VoiceOver dit les huit textes de la page, dans l'ordre. Usage : ADRESSE=<adresse de la page> node lire_safari.mjs
import guidepup from "@guidepup/guidepup";
import { execFileSync } from "node:child_process";
import { mkdirSync, writeFileSync } from "node:fs";

const { voiceOver, voiceOverKeyCodeCommands, macOSActivate, MacOSApplications, MacOSKeyCodes } = guidepup;
const ADRESSE = process.env.ADRESSE;
const SORTIE = "resultats";
const ATTENDU = ["Titre d'essai", "Un paragraphe d'essai", "Lien d'essai", "Bouton d'essai", "Un carré bleu",
  "Premier point", "Second point", "Fin de la page"];
const pause = (ms) => new Promise((r) => setTimeout(r, ms));
const propre = (t) => String(t).replace(/[’‘]/g, "'");
mkdirSync(SORTIE, { recursive: true });
const journal = [];
const note = (t) => { console.log(t); journal.push(t); };

note(`Safari ${execFileSync("defaults", ["read", "/Applications/Safari.app/Contents/Info.plist",
  "CFBundleShortVersionString"]).toString().trim()}`);
note(`Adresse : ${ADRESSE}`);
execFileSync("open", ["-a", "Safari", ADRESSE]);
await pause(6000);

let erreur = null;
await voiceOver.start();
try {
  await macOSActivate(MacOSApplications.Safari);
  await pause(1000);
  const annuler = () => voiceOver.perform({ keyCode: MacOSKeyCodes.Control }, { capture: false });
  let dit = "";
  for (let i = 0; i < 10 && !dit.toLowerCase().includes("item chooser"); i++) {
    await annuler(); await pause(100);
    await voiceOver.perform({ keyCode: MacOSKeyCodes.Escape }, { capture: false }); await pause(100);
    await voiceOver.perform(voiceOverKeyCodeCommands.openItemChooser, { capture: true });
    dit = await voiceOver.lastSpokenPhrase();
  }
  note(`Item Chooser : « ${dit} »`);
  let trouve = false;
  for (let essai = 0; essai < 10 && !trouve; essai++) {
    for (const c of "web content") {
      await annuler(); await pause(100);
      await voiceOver.type(c, { capture: "initial" });
      if ((await voiceOver.lastSpokenPhrase()).toLowerCase().includes("web content")) { trouve = true; break; }
    }
    if (!trouve) { await voiceOver.perform({ keyCode: MacOSKeyCodes.Backspace }, { capture: false }); await pause(100); }
  }
  if (!trouve) throw new Error("« web content » introuvable dans l'Item Chooser");
  await voiceOver.perform({ keyCode: MacOSKeyCodes.Enter }, { capture: false });
  await voiceOver.interact({ capture: false });
  await pause(300);
  await voiceOver.clearSpokenPhraseLog();
  await voiceOver.clearItemTextLog();
  for (let i = 1; i <= 14; i++) {
    await voiceOver.next();
    note(`${i}\t${propre(await voiceOver.lastSpokenPhrase())}`);
  }
} catch (e) {
  erreur = e;
  note(`erreur du banc : ${String(e).slice(0, 300)}`);
} finally {
  try { execFileSync("screencapture", ["-x", `${SORTIE}/ecran.png`]); } catch { note("pas de capture d'écran"); }
  await voiceOver.stop();
}

const lu = journal.join("\n");
let position = 0, bons = 0;
for (const texte of ATTENDU) {
  const i = lu.indexOf(texte, position);
  if (i >= 0) { bons++; position = i + texte.length; } else note(`⚠ pas entendu, ou pas dans l'ordre : « ${texte} »`);
}
note(`${bons} texte(s) sur ${ATTENDU.length} entendus dans l'ordre`);
writeFileSync(`${SORTIE}/journal.txt`, journal.join("\n") + "\n");
process.exit(!erreur && bons === ATTENDU.length ? 0 : 1);
