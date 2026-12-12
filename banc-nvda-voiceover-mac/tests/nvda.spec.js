// NVDA (version empaquetée par Guidepup) avec Chrome, sur une machine Windows de GitHub.
const { nvdaTest: test } = require('@guidepup/playwright');
const { lireTout } = require('./lire');

test('NVDA lit la page', async ({ page, nvda }) => {
  await lireTout(page, nvda, 'nvda');
});
