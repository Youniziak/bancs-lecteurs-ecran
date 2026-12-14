// Banc Safari : VoiceOver lit des pages dans le vrai Safari, sur une machine macOS de GitHub.
// Pas de Playwright : Safari ouvre la page (open -a Safari), puis VoiceOver entre dans la page comme le fait
// navigateToWebContent() de @guidepup/playwright 0.21.0 (l'Item Chooser, « web content », puis interact), et avance
// élément par élément jusqu'à la fin de la page.
// 1. Notre page d'essai (ADRESSE) : réussi si VoiceOver dit les huit textes de la page, dans l'ordre. Ce qu'il dit est
//    écrit dans le journal public, puisque c'est notre page.
// 2. Seulement si l'essai a réussi : les pages de LISTE (facultatif), une visite chacune. Ce que dit VoiceOver va dans
//    resultats_site/, chiffré ensuite ; le journal public ne montre que des nombres.
// Usage : ADRESSE=<notre page> [LISTE=<fichier d'adresses>] node lire_safari.mjs
import guidepup from "@guidepup/guidepup";
import { execFileSync } from "node:child_process";
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";

const { voiceOver, voiceOverKeyCodeCommands, macOSActivate, MacOSApplications, MacOSKeyCodes } = guidepup;
const ESSAI = process.env.ADRESSE;
const LISTE = process.env.LISTE;
const SORTIE = "resultats";
const SORTIE_SITE = "resultats_site";
const ATTENDU = ["Titre d'essai", "Un paragraphe d'essai", "Lien d'essai", "Bouton d'essai", "Un carré bleu",
  "Premier point", "Second point", "Fin de la page"];
const pause = (ms) => new Promise((r) => setTimeout(r, ms));
const propre = (t) => String(t ?? "").replace(/[’‘]/g, "'");
mkdirSync(SORTIE, { recursive: true });
mkdirSync(SORTIE_SITE, { recursive: true });
const journal = [];
const note = (t) => { console.log(t); journal.push(t); };

async function entrerDansLaPage() {
  // comme navigateToWebContent() : l'Item Chooser, « web content », Entrée, puis interact
  const annuler = () => voiceOver.perform({ keyCode: MacOSKeyCodes.Control }, { capture: false });
  let dit = "";
  for (let i = 0; i < 10 && !dit.toLowerCase().includes("item chooser"); i++) {
    await annuler(); await pause(100);
    await voiceOver.perform({ keyCode: MacOSKeyCodes.Escape }, { capture: false }); await pause(100);
    await voiceOver.perform(voiceOverKeyCodeCommands.openItemChooser, { capture: true });
    dit = await voiceOver.lastSpokenPhrase();
  }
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
  await voiceOver.interact();
  await pause(300);
  return propre(await voiceOver.lastSpokenPhrase());
}

async function lire(adresse, max, lignes) {
  // rend le nombre d'éléments lus, et si la fin de la page a été repérée : les 8 dernières phrases n'ont plus que deux
  // valeurs au plus (à la fin, VoiceOver redit le dernier élément, en alternance avec une phrase vide)
  execFileSync("open", ["-a", "Safari", adresse]);
  await pause(8000);
  await macOSActivate(MacOSApplications.Safari);
  await pause(1000);
  lignes.push(`0\t${await entrerDansLaPage()}`);
  await voiceOver.clearSpokenPhraseLog();
  await voiceOver.clearItemTextLog();
  const dernieres = [];
  for (let i = 1; i <= max; i++) {
    await voiceOver.next();
    const dit = propre(await voiceOver.lastSpokenPhrase());
    lignes.push(`${i}\t${dit}`);
    dernieres.push(dit);
    if (dernieres.length > 8) dernieres.shift();
    if (dernieres.length === 8 && new Set(dernieres).size <= 2) return { lus: i, fin: true };
  }
  return { lus: max, fin: false };
}

note(`Safari ${execFileSync("defaults", ["read", "/Applications/Safari.app/Contents/Info.plist",
  "CFBundleShortVersionString"]).toString().trim()}`);
let erreur = null, essaiReussi = false;
const bilan = [];
await voiceOver.start();
try {
  // 1. notre page
  const lignesEssai = [];
  await lire(ESSAI, 14, lignesEssai);
  for (const l of lignesEssai) note(l);
  const lu = lignesEssai.join("\n");
  let position = 0, bons = 0;
  for (const texte of ATTENDU) {
    const i = lu.indexOf(texte, position);
    if (i >= 0) { bons++; position = i + texte.length; } else note(`⚠ pas entendu, ou pas dans l'ordre : « ${texte} »`);
  }
  note(`${bons} texte(s) sur ${ATTENDU.length} entendus dans l'ordre`);
  essaiReussi = bons === ATTENDU.length;
  try { execFileSync("screencapture", ["-x", `${SORTIE}/ecran.png`]); } catch { note("pas de capture d'écran"); }

  // 2. les pages du site, seulement si l'essai a réussi
  if (LISTE && essaiReussi) {
    const adresses = readFileSync(LISTE, "utf8").split("\n").map((l) => l.trim()).filter((l) => l && !l.startsWith("#"));
    for (const [k, adresse] of adresses.entries()) {
      const n = String(k + 1).padStart(2, "0");
      const lignes = [`# ${adresse}`];
      try {
        const r = await lire(adresse, 700, lignes);
        note(`page ${k + 1} sur ${adresses.length} : ${r.lus} éléments lus, fin de la page repérée : ${r.fin ? "oui" : "non"}`);
        bilan.push(true);
      } catch (e) {
        lignes.push(`[erreur du banc : ${String(e).slice(0, 300)}]`);
        note(`page ${k + 1} sur ${adresses.length} : erreur du banc`);
        bilan.push(false);
      }
      writeFileSync(`${SORTIE_SITE}/${n}_voiceover_safari.txt`, lignes.join("\n") + "\n");
      try { execFileSync("screencapture", ["-x", `${SORTIE_SITE}/${n}_ecran.png`]); } catch { /* sans capture */ }
    }
  } else if (LISTE) {
    note("pages du site non lues : l'essai sur notre page n'a pas réussi");
  }
} catch (e) {
  erreur = e;
  note(`erreur du banc : ${String(e).slice(0, 300)}`);
} finally {
  await voiceOver.stop();
}
writeFileSync(`${SORTIE}/journal.txt`, journal.join("\n") + "\n");
process.exit(!erreur && essaiReussi && bilan.every(Boolean) ? 0 : 1);
