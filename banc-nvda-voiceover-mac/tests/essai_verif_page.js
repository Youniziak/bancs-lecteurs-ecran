// Essai de verif_page.js sur des fautes posées exprès, sans lecteur d'écran : node tests/essai_verif_page.js
// 1) adresses, 2) titres de niveau 1 et listes de titres, 3) le premier h1 visible d'une vraie page (Chromium),
// 4) un clic au milieu de la page, comme Guidepup, sur une page où un lien couvre le milieu : le changement d'adresse
//    doit se voir. 5) les éléments atteignables au clavier : la page d'essai du test de chaos en a un (son lien), la
//    page rien_au_clavier.html (faute posée exprès) aucun. Sort avec le code 1 si un essai ne donne pas le résultat
//    attendu.
const { chromium } = require('playwright');
const path = require('path');
const { pathToFileURL } = require('url');
const { memeAdresse, titre1, contientTitre1, atteignablesAuClavier, expressionArret, bloquerNavigation } = require('./verif_page');

let rate = 0;
const essai = (nom, obtenu, attendu) => {
  const ok = obtenu === attendu;
  if (!ok) rate++;
  console.log(`${ok ? 'ok   ' : 'RATÉ '} ${nom} : ${obtenu}${ok ? '' : ` (attendu ${attendu})`}`);
};

essai('même adresse, barre finale en plus', memeAdresse('https://www.okeenea.com/contact', 'https://www.okeenea.com/contact/'), true);
essai('même adresse, ancre en plus', memeAdresse('https://www.okeenea.com/contact#form', 'https://www.okeenea.com/contact'), true);
essai('autre page (faute posée)', memeAdresse('https://www.okeenea.com/nos-offres/accompagnement-expert-en-accessibilite-et-inclusion', 'https://www.okeenea.com/contact'), false);
essai('fichier de démonstration, même fichier', memeAdresse('file:///a/demo/fautes.html', 'file:///a/demo/fautes.html'), true);

// L'expression d'arrêt : sans majuscule, la casse ne compte pas ; avec une majuscule, elle compte (services coupés, 12
// décembre : VoiceOver dit « Notre société » pour le bouton du menu devenu simple texte)
const sansCasse = expressionArret('^\\s*(notre société|our company)\\s*$'), avecCasse = expressionArret('^\\s*(NOTRE SOCIÉTÉ|OUR COMPANY)\\s*$');
essai('expression sans majuscule : le pied de page', sansCasse.test('NOTRE SOCIÉTÉ'), true);
essai('expression sans majuscule : le menu aussi (ce qui arrêtait VoiceOver trop tôt)', sansCasse.test('Notre société'), true);
essai('expression avec majuscules : le pied de page', avecCasse.test('NOTRE SOCIÉTÉ'), true);
essai('expression avec majuscules : pas le menu', avecCasse.test('Notre société'), false);
essai('« \\S » ne rend pas la casse obligatoire', expressionArret('^\\S*histoire').test('Histoire et Engagements'), true);

// Listes tirées des relevés du 10 décembre 2026
const carltonFaux = ['1\tFaites rayonner votre ville avec des bâtiments accessibles, heading, level 1', '2\tIls nous font confiance, heading, level 3'];
const carltonBon = ['1\tEntretien avec la directrice du M Gallery Carlton de Lyon., heading, level 1'];
const h1Carlton = 'Entretien avec la directrice du MGallery Carlton de Lyon.';
essai('liste d\'une autre page (faute posée)', contientTitre1(carltonFaux, h1Carlton), false);
essai('bonne liste (« M Gallery » dit en deux mots)', contientTitre1(carltonBon, h1Carlton), true);
essai('« 100% » dit « 100 pour cent »', contientTitre1(['1\tVille de Bayonne : 100 pour cent des traversées piétonnes, heading, level 1'], 'Ville de Bayonne : 100% des traversées piétonnes équipées'), true);
essai('VoiceOver, « heading level 1 » devant', contientTitre1(['1\theading level 1 Prenez contact avec nous dès aujourd\'hui'], 'Prenez contact avec nous dès aujourd’hui'), true);
essai('page sans titre de niveau 1', contientTitre1(['1\tButton Text'], ''), true);

(async () => {
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1280, height: 720 } });
  await p.setContent('<h1 style="display:none">Caché</h1><h1>Titre visible</h1><p>texte</p>');
  essai('premier h1 visible', await titre1(p), 'Titre visible');
  await p.setContent('<p>sans titre</p>');
  essai('pas de h1', await titre1(p), '');
  // Un lien qui couvre tout l'écran : le clic au milieu de la page change de page, comme on le soupçonne sur NVDA.
  await p.route('https://essai.local/**', r => r.fulfill({ contentType: 'text/html', body: r.request().url().endsWith('/autre')
    ? '<h1>Autre page</h1>'
    : '<h1>Page voulue</h1><a href="/autre" style="position:fixed;inset:0;display:block">lien qui couvre tout</a>' }));
  await p.goto('https://essai.local/voulue');
  const attendue = p.url();
  await p.locator('body').click();
  await p.waitForURL('**/autre');
  essai('clic au milieu qui change de page (faute posée) : adresse', memeAdresse(p.url(), attendue), false);
  essai('… et le h1 de la page voulue manque dans ce qu\'on lit ensuite', contientTitre1([`1\t${await titre1(p)}, heading, level 1`], 'Page voulue'), false);
  const demo = nom => pathToFileURL(path.join(__dirname, '..', 'demo', nom)).href;
  await p.goto(demo('chaos.html'));
  essai('page d\'essai du test de chaos : éléments atteignables au clavier', await atteignablesAuClavier(p), 1);
  await p.goto(demo('rien_au_clavier.html'));
  essai('page sans rien d\'atteignable (faute posée) : éléments atteignables au clavier', await atteignablesAuClavier(p), 0);
  await p.setContent('<a href="#a" style="display:none">caché</a><a href="#b" tabindex="-1">hors Tab</a><button disabled>éteint</button><a>sans adresse</a>');
  essai('lien caché, tabindex négatif, bouton éteint, lien sans adresse : rien d\'atteignable', await atteignablesAuClavier(p), 0);
  // Le clic de placement sans JavaScript (perturbation « sansjs ») : le bloqueur en script laisse partir la page, le
  // blocage dans le navigateur (bloquerNavigation) la garde
  for (const avecBlocage of [false, true]) {
    const ctx = await b.newContext({ javaScriptEnabled: false, viewport: { width: 1280, height: 720 } }); const q = await ctx.newPage();
    await q.route('https://essai.local/**', r => r.fulfill({ contentType: 'text/html', body: r.request().url().endsWith('/autre')
      ? '<h1>Autre page</h1>' : '<h1>Page voulue</h1><a href="/autre" style="position:fixed;inset:0;display:block">lien qui couvre tout</a>' }));
    await q.goto('https://essai.local/voulue'); const voulue = q.url();
    await q.evaluate(() => { window.__b = e => { e.preventDefault(); e.stopPropagation(); }; window.addEventListener('click', window.__b, true); });
    const debloquer = avecBlocage ? await bloquerNavigation(q) : async () => {};
    await q.locator('body').click(); await q.waitForTimeout(1500); await debloquer();
    essai(`sans JavaScript, clic au milieu, ${avecBlocage ? 'avec' : 'sans'} le blocage dans le navigateur : reste sur la page`, memeAdresse(q.url(), voulue), avecBlocage);
    await ctx.close();
  }
  await b.close();
  console.log(rate ? `${rate} essai(s) raté(s)` : 'Tous les essais donnent le résultat attendu.');
  process.exit(rate ? 1 : 0);
})();
