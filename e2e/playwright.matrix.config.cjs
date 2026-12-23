const path = require('node:path');
const { defineConfig, devices } = require('@playwright/test');
const base = require('./playwright.config.cjs');

const reportDir = process.env.FLOTISH_E2E_MATRIX_REPORT_DIR;

module.exports = defineConfig({
  ...base,
  workers: 1,
  fullyParallel: false,
  retries: 0,
  projects: [
    ...base.projects,
    { name: 'firefox', use: { ...devices['Desktop Firefox'] } },
    { name: 'webkit', use: { ...devices['Desktop Safari'] } },
  ],
  ...(reportDir ? {
    outputDir: path.join(reportDir, 'artifacts'),
    reporter: [
      ['list'],
      ['html', { outputFolder: path.join(reportDir, 'html'), open: 'never' }],
      ['json', { outputFile: path.join(reportDir, 'result.json') }],
    ],
  } : {}),
});
