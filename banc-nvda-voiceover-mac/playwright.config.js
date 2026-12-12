// Guidepup impose : un seul test à la fois, navigateur visible (un lecteur d'écran ne lit pas un navigateur caché).
const { devices } = require('@playwright/test');
const { withGuidepup } = require('@guidepup/playwright');
// Test de chaos (PERTURBATION=sansjs, voir tests/lire.js) : le navigateur n'exécute pas les scripts des pages
const SANS_JS = process.env.PERTURBATION === 'sansjs';

module.exports = withGuidepup({
  testDir: './tests',
  timeout: 150 * 60 * 1000,   // une liste de pages peut prendre plus d'une heure sur une machine
  retries: 0,
  reporter: 'list',
  projects: [
    { name: 'nvda', testMatch: /nvda\.spec\.js/, use: { ...devices['Desktop Chrome'], javaScriptEnabled: !SANS_JS } },
    { name: 'voiceover', testMatch: /voiceover\.spec\.js/, use: { ...devices['Desktop Safari'], javaScriptEnabled: !SANS_JS } },
  ],
});
