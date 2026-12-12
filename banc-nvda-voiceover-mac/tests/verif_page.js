// Vérifie qu'un relevé vient bien de la page voulue.
// Le 10 décembre 2026 (exécution 48597990893), sur 5 pages du site d'Okeenea, la liste des titres de NVDA était celle
// d'une autre page : contact et métropole de Lyon ont donné les titres de la page « accompagnement expert », hôtel
// Carlton, Paris et Roanne ceux de la page « collectivité publique ». Le journal de NVDA passe de « link, home » au
// titre de niveau 1 de l'autre page. Le parcours et la tabulation de ces pages étaient bons. Cause pas trouvée : piste,
// le clic que fait Guidepup au milieu de la page avant de lire (navigateToWebContent, page.locator("body").click()),
// mais il ne change pas de page quand on le refait sans lecteur d'écran (Chromium, 1280 × 720).
// Deux contrôles, donc : l'adresse du navigateur, et le titre de niveau 1 de la page dans la liste des titres.

// Lettres et chiffres seulement, sans accents ni majuscules : « Ville de Bayonne : 100% » et « ville de bayonne :
// 100 pour cent » commencent pareil.
const lettres = s => (s || '').normalize('NFKD').replace(/[̀-ͯ]/g, '').toLowerCase().replace(/[^a-z0-9]/g, '');

// Deux adresses désignent-elles la même page (sans la barre finale, la requête ni l'ancre) ?
function memeAdresse(a, b) {
  const n = s => {
    try {
      const u = new URL(s);
      return (u.protocol === 'file:' ? u.protocol + u.pathname : u.origin + u.pathname).replace(/\/$/, '');
    } catch (e) { return String(s); }
  };
  return n(a) === n(b);
}

// Le premier titre de niveau 1 qui a du texte visible, ou '' s'il n'y en a pas.
async function titre1(page) {
  return page.evaluate(() => {
    // innerText d'un élément caché (display: none) rend tout son texte : on regarde d'abord s'il est affiché.
    for (const h of document.querySelectorAll('h1')) {
      if (!h.getClientRects().length || getComputedStyle(h).visibility === 'hidden') continue;
      const t = (h.innerText || '').trim();
      if (t) return t;
    }
    return '';
  }).catch(() => '');
}

// Combien d'éléments de la page s'atteignent avec la touche Tab (liens, boutons, champs, cadres…, affichés, sans
// tabindex négatif ni « disabled »). Guidepup place NVDA dans la page avec un Tab : à 0, ce Tab sort de la page.
async function atteignablesAuClavier(page) {
  return page.evaluate(() => {
    const sel = 'a[href], area[href], button, input:not([type="hidden"]), select, textarea, iframe, summary, '
      + 'audio[controls], video[controls], [contenteditable=""], [contenteditable="true"], [tabindex]';
    return [...document.querySelectorAll(sel)].filter(e => {
      if (e.matches('[tabindex^="-"]') || e.matches(':disabled')) return false;
      return e.getClientRects().length > 0 && getComputedStyle(e).visibility !== 'hidden';
    }).length;
  }).catch(() => -1);
}

// La liste des titres contient-elle le début du titre de niveau 1 (ses 12 premières lettres ou chiffres) ?
// Sans titre de niveau 1 sur la page, il n'y a rien à vérifier.
function contientTitre1(lignes, h1) {
  const cle = lettres(h1).slice(0, 12);
  if (!cle) return true;
  return lettres(lignes.join(' ')).includes(cle);
}

// L'expression d'arrêt (FIN, FIN_TAB) : sans majuscule, elle ignore la casse ; avec une majuscule, elle la respecte (comme
// la « casse intelligente » de vim ou de ripgrep). Les lettres des séquences comme \s ou \S ne comptent pas. Le 12
// décembre, sous perturbation (services coupés), VoiceOver lisait le bouton du menu « Notre société » comme un simple
// texte, « Notre société » : l'expression sans casse le prenait pour le début du pied de page, « NOTRE SOCIÉTÉ », et la
// lecture s'arrêtait en haut de la page (exécution 49024305291).
function expressionArret(s) {
  if (!s) return null;
  return new RegExp(s, /[A-ZÀ-ÖØ-Þ]/.test(s.replace(/\\./g, '')) ? '' : 'i');
}

// Pendant que Guidepup place NVDA (son clic au milieu de <body>), la page ne doit pas changer. Le bloqueur écrit en script
// (lire.js) ne marche pas sans JavaScript : le 12 décembre, sous la perturbation « sansjs », le clic est tombé trois fois
// de suite sur un lien de la page Paris (exécution 49024307203). On bloque donc aussi, dans le navigateur, toute
// navigation de la page pendant ce temps. Rend la fonction qui enlève le blocage.
async function bloquerNavigation(page) {
  const h = route => (route.request().isNavigationRequest() && route.request().frame() === page.mainFrame())
    ? route.abort('aborted') : route.fallback();
  await page.route('**/*', h);
  return () => page.unroute('**/*', h).catch(() => {});
}

module.exports = { lettres, memeAdresse, titre1, contientTitre1, atteignablesAuClavier, expressionArret, bloquerNavigation };
