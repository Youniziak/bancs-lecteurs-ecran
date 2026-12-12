// VoiceOver avec WebKit (le moteur de Safari), sur une machine macOS de GitHub.
const { voiceOverTest: test } = require('@guidepup/playwright');
const { lireTout } = require('./lire');

test('VoiceOver lit la page', async ({ page, voiceOver }) => {
  await lireTout(page, voiceOver, 'voiceover');
});
