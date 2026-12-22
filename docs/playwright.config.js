// Playwright config for UMBA DIVE docs verification.
// Uses the local Google Chrome executable so no browser download is required.
const config = {
  testDir: './',
  use: {
    launchOptions: {
      executablePath: '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
    },
    headless: true,
    viewport: { width: 1280, height: 720 },
  },
};
module.exports = config;
