const { test, expect } = require('@playwright/test');
const { readFileSync } = require('node:fs');
const path = require('node:path');
const { createFixture, cleanupFixture, runLocalPython } = require('../scripts/auth-fixture.cjs');

const XLSX = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet';
const workbookScript = readFileSync(path.join(__dirname, '../scripts/workbook.py'), 'utf8');
let fixture;

test.beforeAll(() => {
  test.setTimeout(60_000);
  fixture = createFixture();
});
test.afterAll(() => {
  test.setTimeout(60_000);
  if (fixture) cleanupFixture(fixture);
});

function workbook(action, bytes, rows) {
  const output = runLocalPython(workbookScript, {
    action, workbook: bytes.toString('base64'), rows,
  });
  const marker = output.split(/\r?\n/).find(line => line.startsWith('E2E_WORKBOOK:'));
  if (!marker) throw new Error('Workbook helper did not return a result');
  return JSON.parse(marker.slice('E2E_WORKBOOK:'.length));
}

function responseFor(page, method, pathname) {
  return page.waitForResponse(response =>
    new URL(response.url()).pathname === pathname && response.request().method() === method
  );
}

async function login(page) {
  await page.goto('/login');
  await page.getByLabel('Login', { exact: true }).fill(fixture.admin);
  await page.getByLabel('Hasło', { exact: true }).fill(fixture.adminPassword);
  const pending = responseFor(page, 'POST', '/api/auth/token/');
  await page.getByRole('button', { name: 'Zaloguj się', exact: true }).click();
  const response = await pending;
  expect(response.status()).toBe(200);
  const body = await response.json();
  expect(typeof body.access).toBe('string');
  await expect(page).toHaveURL(/\/dashboard$/);
  return { Authorization: 'Bearer ' + body.access };
}

async function navigation(page, title) {
  await page.getByRole('navigation').getByRole('button', { name: title, exact: true }).click();
  await expect(page.getByRole('heading', { name: title, exact: true })).toBeVisible();
}

async function downloadFile(page, button, method, url, mime, extension) {
  const responsePending = responseFor(page, method, url);
  const downloadPending = page.waitForEvent('download');
  await button.click();
  const response = await responsePending;
  expect(response.status()).toBe(200);
  expect(response.headers()['content-type']).toContain(mime);
  expect(response.headers()['content-disposition']).toContain('attachment');
  const download = await downloadPending;
  expect(download.suggestedFilename().toLowerCase().endsWith(extension)).toBe(true);
  expect(await download.failure()).toBeNull();
  const file = readFileSync(await download.path());
  expect(file.equals(await response.body()), 'Browser download equals server response').toBe(true);
  return file;
}

async function openImport(page, name) {
  await page.getByRole('button', { name: 'Importuj', exact: true }).click();
  const dialog = page.getByRole('dialog', { name });
  await expect(dialog).toBeVisible();
  return dialog;
}

async function importWorkbook(page, dialog, endpoint, button, bytes) {
  await dialog.locator('input[type="file"]').setInputFiles({
    name: 'flotish-import-e2e.xlsx', mimeType: XLSX, buffer: bytes,
  });
  const pending = responseFor(page, 'POST', endpoint);
  await dialog.getByRole('button', { name: button, exact: true }).click();
  const response = await pending;
  expect(response.status()).toBe(200);
  const data = await response.json();
  await expect(dialog.getByRole('status')).toContainText('Wynik importu');
  await expect(dialog.getByRole('button', { name: button, exact: true })).toBeEnabled();
  return data;
}

async function listRecords(request, url, headers) {
  const response = await request.get(url, { headers });
  expect(response.status()).toBe(200);
  const data = await response.json();
  return Array.isArray(data) ? data : data.results;
}

test('vehicles: download template, reject bad XLSX, import, reject duplicate, export XLSX and PDF', async ({ page, request }) => {
  test.setTimeout(120_000);
  const headers = await login(page);
  const registration = 'XI' + fixture.runId.slice(0, 8).toUpperCase();
  await navigation(page, 'Pojazdy');
  const dialog = await openImport(page, 'Import pojazdów');
  const template = await downloadFile(
    page, dialog.getByRole('button', { name: 'Pobierz szablon XLSX', exact: true }),
    'GET', '/api/vehicles/import-template/', XLSX, '.xlsx',
  );

  const file = dialog.locator('input[type="file"]');
  await file.setInputFiles({
    name: 'bad.txt', mimeType: 'text/plain', buffer: Buffer.from('not Excel'),
  });
  await expect(dialog.getByRole('alert')).toContainText('Wybierz plik w formacie XLSX');
  await file.setInputFiles({
    name: 'bad.xlsx', mimeType: XLSX, buffer: Buffer.from('not a ZIP archive'),
  });
  const rejecting = responseFor(page, 'POST', '/api/vehicles/import/');
  await dialog.getByRole('button', { name: 'Importuj pojazdy', exact: true }).click();
  expect((await rejecting).status()).toBe(400);
  await expect(dialog.getByRole('alert')).toBeVisible();
  await expect(dialog.getByRole('button', { name: 'Wybierz plik', exact: true })).toBeEnabled();

  const rows = [
    {
      'Marka': 'Toyota', 'Model': 'Import E2E', 'Numer rejestracyjny': registration,
      'Rok': 2022, 'Typ pojazdu': 'Samochód osobowy', 'Rodzaj paliwa': 'Benzyna',
      'Przebieg': 12345, 'Status': 'Aktywny', 'Spółka': 'E2E Company A',
      'Oddział': '=1+1',
    },
    { 'Marka': 'Brak wymaganych pól' },
  ];
  const payload = Buffer.from(workbook('fill', template, rows).workbook, 'base64');
  const first = await importWorkbook(page, dialog, '/api/vehicles/import/', 'Importuj pojazdy', payload);
  expect(first).toMatchObject({ imported: 1, skipped: 0, errors_count: 1 });
  expect(first.errors[0].row).toBe(3);
  const repeated = await importWorkbook(page, dialog, '/api/vehicles/import/', 'Importuj pojazdy', payload);
  expect(repeated).toMatchObject({ imported: 0, skipped: 1, errors_count: 2 });
  await dialog.locator('.vehicle-import-cancel').click();
  await expect(dialog).toHaveCount(0);

  const imported = page.locator('.vehicles-table-row-bulk').filter({
    has: page.getByText(registration, { exact: true }),
  });
  await expect(imported).toBeVisible();
  const list = await listRecords(request, '/api/vehicles/?page_size=100', headers);
  const matches = list.filter(item => item.registration_number === registration);
  expect(matches).toHaveLength(1);
  expect(matches[0]).toMatchObject({ brand: 'Toyota', model: 'Import E2E', mileage: 12345, branch: '=1+1' });
  expect(list.some(item => item.registration_number === fixture.foreignRegistration)).toBe(false);

  const exported = await downloadFile(
    page, page.getByRole('button', { name: 'Eksportuj', exact: true }),
    'POST', '/api/vehicles/export/', XLSX, '.xlsx',
  );
  const sheet = workbook('inspect', exported);
  expect(sheet.sheet).toBe('Pojazdy');
  expect(sheet.formulaCount).toBe(0);
  expect(sheet.rows).toHaveLength(2);
  expect(sheet.rows).toEqual(expect.arrayContaining([
    expect.objectContaining({ 'Numer rejestracyjny': fixture.ownRegistration }),
    expect.objectContaining({
      'Numer rejestracyjny': registration, 'Marka': 'Toyota', 'Model': 'Import E2E',
      'Przebieg [km]': 12345, 'Oddział': "'=1+1",
    }),
  ]));
  expect(sheet.rows.some(row => row['Numer rejestracyjny'] === fixture.foreignRegistration)).toBe(false);

  const actions = imported.getByRole('button', { name: 'Akcje pojazdu', exact: true });
  await actions.scrollIntoViewIfNeeded();
  await actions.click();
  const menu = page.locator('#' + await actions.getAttribute('aria-controls'));
  await menu.getByRole('button', { name: 'Szczegóły', exact: true }).click();
  await expect(page.getByRole('heading', { name: 'Toyota Import E2E', exact: true })).toBeVisible();
  const pdf = await downloadFile(
    page, page.getByRole('button', { name: 'Eksportuj kartę PDF', exact: true }),
    'GET', '/api/vehicles/' + matches[0].id + '/card-pdf/', 'application/pdf', '.pdf',
  );
  expect(pdf.length).toBeGreaterThan(1000);
  expect(pdf.subarray(0, 5).toString('ascii')).toBe('%PDF-');
  expect(pdf.subarray(-128).toString('ascii')).toContain('%%EOF');
});

test('drivers: download template, import, reject duplicate and export XLSX', async ({ page, request }) => {
  test.setTimeout(120_000);
  const headers = await login(page);
  const license = 'XI' + fixture.runId.slice(0, 8).toUpperCase();
  await navigation(page, 'Kierowcy');
  const dialog = await openImport(page, 'Import kierowców');
  const template = await downloadFile(
    page, dialog.getByRole('button', { name: 'Pobierz szablon XLSX', exact: true }),
    'GET', '/api/drivers/import-template/', XLSX, '.xlsx',
  );
  const rows = [
    {
      'Imię': 'Kamil', 'Nazwisko': 'Importowy', 'Numer prawa jazdy': license,
      'Kategorie prawa jazdy': 'B', 'Telefon': '+48500600123',
    },
    { 'Imię': 'Brak nazwiska' },
  ];
  const payload = Buffer.from(workbook('fill', template, rows).workbook, 'base64');
  const first = await importWorkbook(page, dialog, '/api/drivers/import/', 'Importuj kierowców', payload);
  expect(first).toMatchObject({ imported: 1, skipped: 0, errors_count: 1 });
  expect(first.errors[0].row).toBe(3);
  const repeated = await importWorkbook(page, dialog, '/api/drivers/import/', 'Importuj kierowców', payload);
  expect(repeated).toMatchObject({ imported: 0, skipped: 1, errors_count: 2 });
  await dialog.locator('.driver-import-cancel').click();
  await expect(dialog).toHaveCount(0);

  const imported = page.locator('.drivers-table-row-bulk').filter({
    has: page.getByText(license, { exact: true }),
  });
  await expect(imported).toBeVisible();
  const list = await listRecords(request, '/api/drivers/?page_size=100', headers);
  const matches = list.filter(item => item.license_number === license);
  expect(matches).toHaveLength(1);
  expect(matches[0]).toMatchObject({
    first_name: 'Kamil', last_name: 'Importowy', phone_number: '+48500600123',
    license_categories: ['B'],
  });

  const exported = await downloadFile(
    page, page.getByRole('button', { name: 'Eksportuj', exact: true }),
    'POST', '/api/drivers/export/', XLSX, '.xlsx',
  );
  const sheet = workbook('inspect', exported);
  expect(sheet.sheet).toBe('Kierowcy');
  expect(sheet.formulaCount).toBe(0);
  expect(sheet.rows).toHaveLength(2);
  expect(sheet.rows).toEqual(expect.arrayContaining([
    expect.objectContaining({ 'Imię': 'E2E', 'Nazwisko': 'Driver' }),
    expect.objectContaining({
      'Imię': 'Kamil', 'Nazwisko': 'Importowy', 'Numer prawa jazdy': license,
      'Kategorie prawa jazdy': 'B', 'Numer telefonu': "'+48500600123",
    }),
  ]));
});
