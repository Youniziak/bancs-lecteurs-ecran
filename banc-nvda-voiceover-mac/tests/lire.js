// Ce que font les deux lecteurs d'écran (NVDA et VoiceOver) : ouvrir la page, se placer au début du contenu, puis
// 1) le parcours : « élément suivant », jusqu'à PAS fois, en gardant chaque phrase dite ;
// 2) les titres : « titre suivant », jusqu'à TITRES fois (arrêt quand le même titre revient trois fois de suite) ;
// 3) si TABS est donné : la touche Tab, jusqu'à TABS fois, comme une personne qui se déplace au clavier ; après chaque
//    Tab, tout ce que le lecteur a dit depuis le Tab précédent (souvent plusieurs phrases : la zone, puis l'élément).
// Une page : ADRESSE (vide : la page d'essai du banc, demo/fautes.html, avec ses fautes posées exprès).
// Plusieurs pages : LISTE, un fichier de ce dossier avec une adresse par ligne (ou le nom d'une page de demo/).
// Plusieurs machines peuvent se partager la liste : la machine LOT (0, 1, …) sur LOTS lit une page sur LOTS.
// FIN : une expression ; le parcours s'arrête sur la phrase qui la vérifie (pour le site d'Okeenea : le début du pied de
// page, « NOTRE SOCIÉTÉ » ou « OUR COMPANY », pareil sur toutes les pages et déjà lu sur la page d'accueil).
// FIN_TAB : pareil pour la tabulation (le premier lien du pied de page). Une expression sans majuscule ignore la casse ;
// avec une majuscule, elle la respecte (voir expressionArret dans verif_page.js). Le parcours s'arrête aussi quand la même phrase
// revient cinq fois de suite (bout de la page), la tabulation quand une même suite d'annonces se répète.
// MODES : parcours, titres, tabulation (par défaut les trois), pour ne relire qu'une façon.
// PERTURBATION (test de chaos) : lire la page quand les choses vont mal. services : les services d'autres sites ne
// répondent pas (tout ce qui ne vient pas du site lui-même ; SITE_PROPRE : des sites à laisser passer, séparés par des
// virgules ; BLOQUER : ne couper que ces sites-là) ; sansjs : sans JavaScript (réglé dans playwright.config.js) ;
// sanscss : sans feuilles de style ; etroit : fenêtre de 320 pixels de large ; lente : connexion lente, 400 kbit/s et
// 400 ms (Chrome seulement, donc NVDA). La perturbation reste dans le navigateur du banc. Chaque relevé le dit, à la fin
// (ligne « === perturbation : … === »).
// Tout ce qui est dit est gardé dans sortie/ (ou sortie/<numéro>_<page>/ avec une liste) : <lecteur>_parcours.txt,
// <lecteur>_titres.txt, <lecteur>_tabulation.txt, <lecteur>_journal.json (le journal complet), des captures de la page,
// et, avec une liste, sortie/<lecteur>_index.tsv (une ligne par page : lignes lues, durée, erreur).
const fs = require('fs');
const path = require('path');
const { pathToFileURL } = require('url');
const { memeAdresse, titre1, contientTitre1, atteignablesAuClavier, expressionArret, bloquerNavigation } = require('./verif_page');

const RACINE = path.join(__dirname, '..');
const SORTIE = path.join(RACINE, 'sortie');
fs.mkdirSync(SORTIE, { recursive: true });
const demo = nom => pathToFileURL(path.join(RACINE, 'demo', nom)).href;
const ADRESSE = process.env.ADRESSE || demo('fautes.html');
const PAS = parseInt(process.env.PAS || '60', 10);
const TITRES = parseInt(process.env.TITRES || '40', 10);
const TABS = parseInt(process.env.TABS || '0', 10);
const FIN = expressionArret(process.env.FIN);
const FIN_TAB = expressionArret(process.env.FIN_TAB);
const LISTE = process.env.LISTE || '';
const LOT = parseInt(process.env.LOT || '0', 10);
const LOTS = parseInt(process.env.LOTS || '1', 10);
// MODES : les façons de lire, parmi parcours, titres, tabulation (par défaut les trois)
const MODES = (process.env.MODES || 'parcours,titres,tabulation').split(',').map(m => m.trim());
// CAPTURES=0 : pas de captures d'écran (sur un site entier, elles remplissent le stockage de GitHub ; le texte suffit)
const CAPTURES = (process.env.CAPTURES || '1') !== '0';
const PERTURBATIONS = ['services', 'sansjs', 'sanscss', 'etroit', 'lente'];
const PERTURBATION = process.env.PERTURBATION || '';
if (PERTURBATION && !PERTURBATIONS.includes(PERTURBATION)) throw new Error(`PERTURBATION inconnue : ${PERTURBATION} (au choix : ${PERTURBATIONS.join(', ')})`);
const SITE_PROPRE = (process.env.SITE_PROPRE || '').split(',').map(s => s.trim()).filter(Boolean);
const BLOQUER = (process.env.BLOQUER || '').split(',').map(s => s.trim()).filter(Boolean);
let hoteCible = '';            // le site de la page en cours (services : tout autre site est coupé)
let noteLente = '';            // lente : ce qui a été réglé, ou pourquoi ça n'a pas pu l'être
const marquePerturbation = () => PERTURBATION ? [`=== perturbation : ${PERTURBATION}${
  PERTURBATION === 'services' ? ` (services d'autres sites coupés${SITE_PROPRE.length ? ', sauf ' + SITE_PROPRE.join(', ') : ''}${BLOQUER.length ? ' ; seulement ' + BLOQUER.join(', ') : ''})` : ''}${
  PERTURBATION === 'lente' ? ' (' + noteLente + ')' : ''} ===`] : [];

// NVDA : Guidepup le place dans la page avec la touche Tab (navigateToWebContent, readNextFocusableItem). Sur une page
// où rien ne s'atteint au clavier, ce Tab sort de la page vers la barre d'adresse de Chrome, et NVDA lit la barre au
// lieu de la page : « expanded », « list » (page d'essai du test de chaos, exécutions 49022798190 à 49022820370, le 12
// décembre 2026). Le relevé le dit, pour ne pas prendre ces mots pour ceux de la page.
const marqueSansClavier = (nom, cible) => nom === 'nvda' && cible.atteignables === 0
  ? ["=== attention : rien sur cette page ne s'atteint au clavier ; NVDA a pu lire la barre du navigateur au lieu de la page ==="] : [];

// Une fois, avant la première page : la perturbation qui tient pour toute la lecture
async function perturber(page) {
  if (PERTURBATION === 'services') {
    await page.route('**/*', route => {
      let h = ''; try { h = new URL(route.request().url()).host; } catch (e) { /* adresse sans site */ }
      const coupe = h && h !== hoteCible && !SITE_PROPRE.includes(h) && (!BLOQUER.length || BLOQUER.includes(h));
      return coupe ? route.abort('connectionfailed') : route.continue();
    });
  }
  if (PERTURBATION === 'etroit') await page.setViewportSize({ width: 320, height: 700 });
  if (PERTURBATION === 'lente') {
    page.setDefaultNavigationTimeout(180000);
    try {
      const cdp = await page.context().newCDPSession(page);
      await cdp.send('Network.enable');
      await cdp.send('Network.emulateNetworkConditions', { offline: false, latency: 400, downloadThroughput: 50000, uploadThroughput: 50000 });
      noteLente = '400 kbit/s, 400 ms';
    } catch (e) { noteLente = 'pas possible avec ce navigateur : ' + String(e).slice(0, 80); }
  }
}

// Tab qui sort de la page vers la barre du navigateur : la page est finie
const SORTIE_DE_PAGE = /address and search bar|barre d'adresse|tool ?bar|google chrome/i;

const ecrit = (dossier, f, lignes) => fs.writeFileSync(path.join(dossier, f), lignes.join('\n') + '\n');

// Journal de la page en cours : tout ce que le lecteur a dit, gardé ici, parce que le journal de Guidepup est vidé
// avant chaque retour au début de la page (voir ouvre()).
let journalPage = [];
async function garderJournal(lecteur) {
  journalPage = journalPage.concat(await lecteur.spokenPhraseLog());
  await lecteur.clearSpokenPhraseLog();
}

function pages() {
  if (!LISTE) return [{ adresse: ADRESSE, nom: '', dossier: SORTIE }];
  const lignes = fs.readFileSync(path.join(RACINE, LISTE), 'utf8').split(/\r?\n/).map(l => l.trim()).filter(l => l && !l.startsWith('#'));
  return lignes.map((l, i) => ({ l, i })).filter(({ i }) => i % LOTS === LOT).map(({ l, i }) => {
    const web = /^https?:\/\//.test(l);
    const court = (web ? (new URL(l).pathname.replace(/^\/|\/$/g, '') || 'accueil') : l.replace(/\.html$/, '')).replace(/[^a-z0-9-]+/gi, '_');
    const nom = `${String(i + 1).padStart(2, '0')}_${court}`;
    return { adresse: web ? l : demo(l), nom, dossier: path.join(SORTIE, nom) };
  });
}

// Les cookies ont-ils déjà été refusés dans ce navigateur ? (le choix est gardé pour les pages suivantes)
let cookiesRefuses = false;
// Une fenêtre qui s'ouvre par-dessus la page pendant la lecture : la lecture s'arrête là. On le marque, pour ne jamais
// prendre une lecture coupée pour une lecture finie.
const FENETRE_GENANTE = /quick note|gestion du consentement|personnalisez vos options web/i;

// Ouvre la page et place le lecteur au début. Rend l'adresse où est arrivé le navigateur (après une éventuelle
// redirection), pour vérifier à la fin que la lecture n'a pas changé de page (voir verif_page.js).
async function ouvre(page, lecteur, cible) {
  try { hoteCible = new URL(cible.adresse).host; } catch (e) { hoteCible = ''; }
  for (let essai = 1; ; essai++) {
    const t0 = Date.now();
    await page.goto(cible.adresse, { waitUntil: 'load' });
    cible.chargement = Math.round((Date.now() - t0) / 1000);
    await page.waitForTimeout(4000);
    // La fenêtre des cookies du site d'Okeenea (Axeptio) est refusée par le navigateur, pas par le lecteur d'écran :
    // elle a été lue à part, sur la page d'accueil. Le choix est gardé pour les pages suivantes.
    // Sur certaines pages, elle arrive plus tard (exécution 48603432373) : on regarde deux fois. Sur la première page
    // d'une exécution, tant qu'elle n'a pas été refusée, on l'attend jusqu'à 20 secondes : le 10 décembre, sur
    // « Histoire et Engagements », elle s'est ouverte en pleine lecture (exécution 48626476931).
    const fois_max = cookiesRefuses ? 2 : 9;
    for (let fois = 0; fois < fois_max; fois++) {
      const non = page.getByRole('button', { name: /non merci/i }).first();
      if (await non.count().catch(() => 0)) {
        await non.click().catch(() => {});
        await page.waitForTimeout(1500);
        cookiesRefuses = true;
        break;
      }
      if (fois < fois_max - 1) await page.waitForTimeout(2500);
    }
    if (PERTURBATION === 'sanscss') {
      // comme « désactiver les styles » des outils d'audit : feuilles de style et styles écrits dans les balises
      await page.evaluate(() => { for (const s of document.styleSheets) { try { s.disabled = true; } catch (e) { /* rien */ } } for (const e of document.querySelectorAll('[style]')) e.removeAttribute('style'); }).catch(() => {});
      await page.waitForTimeout(800);
    }
    const attendue = page.url();
    // Avec NVDA, navigateToWebContent() de @guidepup/playwright 0.21.0 recopie deux fois l'ancien journal dans le
    // nouveau (itemTextLog et spokenPhraseLog sont le même tableau) : le journal double à chaque appel, et au bout d'une
    // quinzaine d'appels la copie dépasse la pile (« Maximum call stack size exceeded », exécution 48597990893).
    // On garde le journal ici et on le vide avant : il n'y a plus rien à recopier.
    await garderJournal(lecteur);
    // Pour placer NVDA dans la page, navigateToWebContent() de @guidepup/playwright 0.21.0 clique au milieu de <body>
    // (navigateNVDAtoWebContent.js : page.locator("body").click()). Sur la page des résultats de recherche d'Inclusive
    // City Maker (?s=beacon), ce clic tombait sur un lien et ouvrait un article, trois fois de suite (exécution
    // 48725725432). Pendant ce placement, le banc empêche donc un clic d'ouvrir quoi que ce soit. Essayé avant avec
    // Playwright seul, sur cette page : sans le bloqueur, la page change ; avec, elle reste. Sans JavaScript, ce bloqueur
    // ne marche pas : bloquerNavigation (verif_page.js) bloque aussi la navigation dans le navigateur.
    const debloquer = await bloquerNavigation(page);
    try {   // le blocage doit tomber même si le placement échoue : sinon, la page suivante ne s'ouvrirait plus
      await page.evaluate(() => {
        window.__bancBloqueClic = e => { e.preventDefault(); e.stopPropagation(); };
        window.addEventListener('click', window.__bancBloqueClic, true);
      }).catch(() => {});
      cible.atteignables = await atteignablesAuClavier(page);
      await lecteur.navigateToWebContent();
      await page.evaluate(() => window.removeEventListener('click', window.__bancBloqueClic, true)).catch(() => {});
    } finally {
      await debloquer();
    }
    if (memeAdresse(page.url(), attendue)) return attendue;
    if (essai >= 3) throw new Error(`la page change avant la lecture, trois fois de suite : ${page.url()}`);
  }
}

// À la fin d'une lecture : une marque si le navigateur n'est plus sur la page lue.
function pageChangee(page, attendue, lignes) {
  if (!memeAdresse(page.url(), attendue)) lignes.push(`=== attention : la page a changé pendant la lecture, ${page.url()} ===`);
}

async function parcours(page, lecteur, nom, cible) {
  if (!PAS) return 0;
  const attendue = await ouvre(page, lecteur, cible);
  if (CAPTURES) await page.screenshot({ path: path.join(cible.dossier, `${nom}_page.png`) });
  const lignes = [`=== ${nom} : ${cible.adresse} : élément suivant, ${PAS} fois au plus ===`, `0\t${await lecteur.lastSpokenPhrase()}`];
  let avant = '', pareil = 0, i = 1;
  for (; i <= PAS; i++) {
    try { await lecteur.next(); } catch (e) { lignes.push(`${i}\t[erreur du banc : ${String(e).slice(0, 160)}]`); break; }
    const p = await lecteur.lastSpokenPhrase();
    lignes.push(`${i}\t${p}`);
    if (FENETRE_GENANTE.test(p)) lignes.push('=== attention : une fenêtre s\'est ouverte par-dessus la page (cookies ou Quick Note) ===');
    if (FIN && FIN.test(p)) { lignes.push('=== arrêt du banc : début du pied de page ==='); break; }
    const cle = p.trim() ? p : avant;   // VoiceOver alterne la dernière phrase et rien, au bout de la page
    pareil = cle === avant ? pareil + 1 : 0; avant = cle;
    if (pareil >= 4) { lignes.push('=== arrêt du banc : la même phrase revient, bout de la page ==='); break; }
    if (i % 40 === 0) {
      ecrit(cible.dossier, `${nom}_parcours.txt`, lignes);
      if (CAPTURES) await page.screenshot({ path: path.join(cible.dossier, `${nom}_element_${i}.png`) });
    }
  }
  pageChangee(page, attendue, lignes);
  lignes.push(...marqueSansClavier(nom, cible), ...marquePerturbation());
  if (PERTURBATION === 'lente') lignes.push(`=== page chargée en ${cible.chargement} s ===`);
  ecrit(cible.dossier, `${nom}_parcours.txt`, lignes);
  return lignes.length - 2;
}

async function titres(page, lecteur, nom, cible) {
  const attendue = await ouvre(page, lecteur, cible);
  const h1 = await titre1(page);
  const lignes = [`=== ${nom} : ${cible.adresse} : titre suivant ===`];
  let avant = '', pareil = 0;
  for (let i = 1; i <= TITRES; i++) {
    try { await lecteur.nextHeading(); } catch (e) { lignes.push(`${i}\t[erreur du banc : ${String(e).slice(0, 160)}]`); break; }
    const p = await lecteur.lastSpokenPhrase();
    lignes.push(`${i}\t${p}`);
    const cle = p.trim() ? p : avant;
    pareil = cle === avant ? pareil + 1 : 0; avant = cle;
    if (pareil >= 2) break;
  }
  pageChangee(page, attendue, lignes);
  lignes.push(...marqueSansClavier(nom, cible), ...marquePerturbation());
  if (PERTURBATION === 'lente') lignes.push(`=== page chargée en ${cible.chargement} s ===`);
  if (!contientTitre1(lignes, h1)) {
    lignes.push(`=== attention : le titre de niveau 1 de la page, « ${h1.slice(0, 80)} », n'est pas dans cette liste : elle vient peut-être d'une autre page ===`);
  }
  ecrit(cible.dossier, `${nom}_titres.txt`, lignes);
  return lignes.length - 1;
}

async function tabulation(page, lecteur, nom, cible) {
  if (!TABS) return 0;
  const attendue = await ouvre(page, lecteur, cible);
  const lignes = [`=== ${nom} : ${cible.adresse} : touche Tab, ${TABS} fois au plus ===`];
  let vu = (await lecteur.spokenPhraseLog()).length;
  const annonces = [];
  for (let i = 1; i <= TABS; i++) {
    try { await lecteur.press('Tab'); } catch (e) { lignes.push(`${i}\t[erreur du banc : ${String(e).slice(0, 160)}]`); break; }
    const tout = await lecteur.spokenPhraseLog();
    const nouveau = tout.slice(vu);
    vu = tout.length;
    const dit = nouveau.length ? nouveau.join(' | ') : '(rien de dit)';
    lignes.push(`${i}\t${dit}`);
    if (FIN_TAB && FIN_TAB.test(dit)) { lignes.push('=== arrêt du banc : premier lien du pied de page ==='); break; }
    if (SORTIE_DE_PAGE.test(dit)) { lignes.push('=== arrêt du banc : Tab est sorti de la page ==='); break; }
    // Tab tourne en rond (Safari : seulement les boutons) quand les dernières annonces répètent, deux fois de suite, la
    // même suite de 1 à 6 annonces. Un même nom qui revient ne suffit pas : NVDA, 10 décembre (exécution 48597990893),
    // trois liens « Contactez-nous » différents sur une page avaient arrêté la tabulation trop tôt.
    annonces.push(dit);
    const n = annonces.length;
    // Une seule annonce répétée ne compte qu'à partir de 8 fois de suite : trois liens « Découvrir » ou « Contact us »
    // à la suite sont courants (exécution 48603432373, neuf pages arrêtées trop tôt).
    const repete = (k, fois) => n >= fois * k && Array.from({ length: fois - 1 }, (_, j) => j).every(j =>
      annonces.slice(n - (j + 1) * k, n - j * k).join('\u0001') === annonces.slice(n - (j + 2) * k, n - (j + 1) * k).join('\u0001'));
    const boucle = repete(1, 8) || [2, 3, 4, 5, 6].some(k => repete(k, 3));
    if (boucle) { lignes.push('=== arrêt du banc : Tab tourne en rond ==='); break; }
    if (i % 20 === 0) {
      ecrit(cible.dossier, `${nom}_tabulation.txt`, lignes);
      if (CAPTURES) await page.screenshot({ path: path.join(cible.dossier, `${nom}_tab_${i}.png`) });
    }
  }
  pageChangee(page, attendue, lignes);
  lignes.push(...marqueSansClavier(nom, cible), ...marquePerturbation());
  if (PERTURBATION === 'lente') lignes.push(`=== page chargée en ${cible.chargement} s ===`);
  ecrit(cible.dossier, `${nom}_tabulation.txt`, lignes);
  return lignes.length - 1;
}

// Lit chaque page de la liste (ou la seule page), et garde le journal de ce qui a été dit pour chacune.
async function lireTout(page, lecteur, nom) {
  const cibles = pages();
  await perturber(page);
  const index = path.join(SORTIE, `${nom}_index.tsv`);
  if (LISTE) fs.writeFileSync(index, 'page\tadresse\tparcours\ttitres\ttabulation\tsecondes\terreur\n');
  for (const cible of cibles) {
    fs.mkdirSync(cible.dossier, { recursive: true });
    const debut = Date.now();
    await garderJournal(lecteur);
    journalPage = [];
    const compte = { parcours: 0, titres: 0, tabulation: 0 };
    let erreur = '';
    try {
      if (MODES.includes('parcours')) compte.parcours = await parcours(page, lecteur, nom, cible);
      if (MODES.includes('titres')) compte.titres = await titres(page, lecteur, nom, cible);
      if (MODES.includes('tabulation')) compte.tabulation = await tabulation(page, lecteur, nom, cible);
    } catch (e) {
      erreur = String(e).replace(/\s+/g, ' ').slice(0, 200);
    }
    await garderJournal(lecteur).catch(() => {});
    fs.writeFileSync(path.join(cible.dossier, `${nom}_journal.json`), JSON.stringify(journalPage, null, 1));
    if (LISTE) {
      fs.appendFileSync(index, [cible.nom, cible.adresse, compte.parcours, compte.titres, compte.tabulation,
        Math.round((Date.now() - debut) / 1000), erreur].join('\t') + '\n');
    }
    console.log(`${nom} ${cible.nom || cible.adresse} : parcours ${compte.parcours}, titres ${compte.titres}, tabulation ${compte.tabulation}${erreur ? ', ERREUR ' + erreur : ''}`);
  }
}

module.exports = { lireTout };
