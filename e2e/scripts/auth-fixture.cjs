const { spawnSync } = require('node:child_process');
const { randomBytes } = require('node:crypto');
const { readFileSync } = require('node:fs');
const path = require('node:path');

const root = path.resolve(__dirname, '../..');
const baseURL = 'http://localhost:5174';
const compose = ['compose', '-p', 'flotish-test', '-f', 'docker-compose.yml'];

function docker(args, input) {
  const result = spawnSync('docker', [...compose, ...args], {
    cwd: root,
    encoding: 'utf8',
    input,
    timeout: 45_000,
    windowsHide: true,
  });
  if (result.error || result.status !== 0) {
    throw new Error(
      'Local Docker fixture command failed: ' +
      (result.error?.message || result.stderr?.trim() || 'unknown error')
    );
  }
  return result.stdout.trim();
}

function checkEnvironment() {
  if (path.basename(root).toLowerCase() !== 'flotish-test') {
    throw new Error('Authenticated E2E tests must run in the flotish-test checkout.');
  }
  const frontend = docker(['port', 'frontend', '80']);
  const backend = docker(['port', 'backend', '8000']);
  if (frontend !== '127.0.0.1:5174' || backend !== '127.0.0.1:8001') {
    throw new Error('Expected the isolated flotish-test ports 5174 and 8001.');
  }
}

function runLocalPython(script, payload) {
  checkEnvironment();
  // Use stdin instead of passing generated passwords or workbook bytes in arguments.
  const input = 'import json\npayload = json.loads(' +
    JSON.stringify(JSON.stringify(payload)) + ')\n' + script;
  return docker(['exec', '-T', 'backend', 'python', '-'], input);
}

function runFixture(payload) {
  const script = readFileSync(path.join(__dirname, 'auth-fixture.py'), 'utf8');
  const output = runLocalPython(script, payload);
  const marker = output.split(/\r?\n/).find((line) => line.startsWith('E2E_FIXTURE:'));
  if (!marker) throw new Error('Django did not return fixture metadata.');
  return JSON.parse(marker.slice('E2E_FIXTURE:'.length));
}

function createFixture() {
  const runId = randomBytes(12).toString('hex');
  const adminPassword = randomBytes(20).toString('hex') + 'Aa1!';
  const memberPassword = randomBytes(20).toString('hex') + 'Aa1!';
  const metadata = runFixture({ action: 'setup', runId, adminPassword, memberPassword });
  return { ...metadata, runId, adminPassword, memberPassword };
}

function cleanupFixture(fixture) {
  runFixture({ action: 'cleanup', runId: fixture.runId });
}

module.exports = { createFixture, cleanupFixture, baseURL, runLocalPython };
