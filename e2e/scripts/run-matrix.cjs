/*
 * Run the complete local Flotish E2E suite without disabling login throttling.
 * No global cache clearing, server configuration changes or production access.
 */
const { spawn } = require('node:child_process');
const { mkdirSync, readFileSync, writeFileSync } = require('node:fs');
const path = require('node:path');
const { randomUUID } = require('node:crypto');

const e2e = path.resolve(__dirname, '..');
const supported = ['chromium', 'firefox', 'webkit'];
const groups = [
  {
    name: 'public-auth',
    files: ['tests/public.spec.cjs', 'tests/authenticated.spec.cjs'],
    tests: 20,
    // One rejected public login, plus six logins in the authenticated tests.
    logins: 7,
  },
  {
    name: 'functional',
    files: ['tests/crud.spec.cjs', 'tests/documents-service.spec.cjs', 'tests/import-export.spec.cjs'],
    tests: 6,
    logins: 6,
  },
];

const pauseMs = 65_000;
const sleep = ms => new Promise(resolve => setTimeout(resolve, ms));

function runPlaywright(browser, group, reportDir) {
  const cli = path.join(path.dirname(require.resolve('@playwright/test/package.json')), 'cli.js');
  return new Promise((resolve, reject) => {
    const child = spawn(process.execPath, [
      cli, 'test', '--config=playwright.matrix.config.cjs',
      '--project=' + browser, '--workers=1', '--retries=0',
      ...group.files,
    ], {
      cwd: e2e,
      stdio: 'inherit',
      env: { ...process.env, FLOTISH_E2E_MATRIX_REPORT_DIR: reportDir },
    });
    child.on('error', reject);
    child.on('exit', (code, signal) => resolve({ code, signal }));
  });
}

function readStats(reportDir) {
  try {
    const report = JSON.parse(readFileSync(path.join(reportDir, 'result.json'), 'utf8'));
    const stats = report.stats;
    if (!stats || !['expected', 'unexpected', 'flaky', 'skipped'].every(
      key => Number.isInteger(stats[key])
    )) return null;
    return {
      passed: stats.expected,
      failed: stats.unexpected,
      flaky: stats.flaky,
      skipped: stats.skipped,
    };
  } catch {
    return null;
  }
}

async function main() {
  const requested = process.argv.slice(2);
  if (requested.includes('--help')) {
    console.log('Usage: node scripts/run-matrix.cjs [chromium] [firefox] [webkit]');
    console.log('No arguments runs all three browsers; allow about 8-12 minutes.');
    return;
  }
  const browsers = requested.length ? [...new Set(requested)] : supported;
  if (browsers.some(browser => !supported.includes(browser))) {
    throw new Error('Choose only chromium, firefox, or webkit.');
  }
  if (groups.some(group => group.logins > 10)) {
    throw new Error('A batch exceeds the Flotish login rate limit.');
  }
  // Match the existing hard guard in auth-fixture.cjs, even before a public test starts.
  if (path.basename(path.dirname(e2e)).toLowerCase() !== 'flotish-test') {
    throw new Error('Run only in the isolated flotish-test checkout.');
  }
  const stamp = new Date().toISOString().replace(/[:.]/g, '-') + '-' + randomUUID().slice(0, 6);
  const root = path.join(e2e, 'playwright-matrix', stamp);
  mkdirSync(root, { recursive: true });
  const results = [];
  const summaryPath = path.join(root, 'summary.json');
  const save = () => writeFileSync(summaryPath, JSON.stringify({
    browsers, plannedTests: browsers.length * 26, results,
  }, null, 2) + '\n');

  for (const browser of browsers) {
    for (const group of groups) {
      // LoginIPThrottle is 10/min. Wait before the first batch as well,
      // because the developer may have just run another test manually.
      console.log('\n[Flotish] 65-second login rate-limit cooldown before ' + browser + ' / ' + group.name);
      await sleep(pauseMs);

      const reportDir = path.join(root, browser, group.name);
      mkdirSync(reportDir, { recursive: true });
      console.log('[Flotish] Running ' + group.tests + ' tests on ' + browser + ' / ' + group.name);
      let execution;
      try {
        execution = await runPlaywright(browser, group, reportDir);
      } catch (error) {
        execution = { code: null, error: error.message };
      }
      const stats = readStats(reportDir);
      const ok = execution.code === 0 && stats !== null &&
        stats.passed === group.tests && stats.failed === 0 &&
        stats.flaky === 0 && stats.skipped === 0;
      results.push({ browser, group: group.name, planned: group.tests, ...execution, stats, ok });
      save();
      console.log('[Flotish] ' + (ok ? 'PASS' : 'FAIL') + ' ' + browser + ' / ' + group.name);
    }
  }

  console.log('\n=== FLOTISH E2E MATRIX SUMMARY ===');
  console.table(results.map(result => ({
    browser: result.browser,
    group: result.group,
    planned: result.planned,
    passed: result.stats?.passed ?? '?',
    failed: result.stats?.failed ?? '?',
    skipped: result.stats?.skipped ?? '?',
    result: result.ok ? 'PASS' : 'FAIL',
  })));
  const passed = results.reduce((sum, result) => sum + (result.stats?.passed ?? 0), 0);
  console.log('Passed: ' + passed + '/' + browsers.length * 26);
  console.log('Summary: ' + summaryPath);
  console.log('Reports: ' + root);
  if (!results.every(result => result.ok)) process.exitCode = 1;
}

main().catch(error => {
  console.error(error.message);
  process.exitCode = 1;
});
