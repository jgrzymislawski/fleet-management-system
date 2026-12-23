const { test, expect } = require('@playwright/test');
const { createFixture, cleanupFixture } = require('../scripts/auth-fixture.cjs');

const PNG = Buffer.from(
  'iVBORw0KGgoAAAANSUhEUgAAABAAAAAQCAIAAACQkWg2AAAAGUlEQVR4nGOMypvGQApgIkn1qIZRDUNKAwBhNAF+eisdnQAAAABJRU5ErkJggg==',
  'base64'
);

let fixture;
test.beforeAll(() => {
  test.setTimeout(60_000);
  fixture = createFixture();
});
test.afterAll(() => {
  test.setTimeout(60_000);
  if (fixture) cleanupFixture(fixture);
});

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

async function openVehicle(page) {
  await page.getByRole('navigation').getByRole('button', { name: 'Pojazdy', exact: true }).click();
  await expect(page.getByRole('heading', { name: 'Pojazdy', exact: true })).toBeVisible();
  const row = page.locator('.vehicles-table-row-bulk').filter({
    has: page.getByText(fixture.ownRegistration, { exact: true }),
  });
  const actions = row.getByRole('button', { name: 'Akcje pojazdu', exact: true });
  await actions.scrollIntoViewIfNeeded();
  await actions.click();
  const menu = page.locator('#' + await actions.getAttribute('aria-controls'));
  await menu.getByRole('button', { name: 'Szczegóły', exact: true }).click();
  await expectVehicle(page);
}

async function expectVehicle(page) {
  await expect(page).toHaveURL(new RegExp('/vehicles/' + fixture.ownVehicleId + '$'));
  await expect(page.getByRole('heading', { name: 'Ford Focus', exact: true })).toBeVisible();
  await expect(page.locator('.vehicle-details-subtitle')).toContainText(fixture.ownRegistration);
}

async function apiRecord(request, url, headers, expected) {
  const response = await request.get(url, { headers });
  expect(response.status()).toBe(200);
  const data = await response.json();
  expect(data).toMatchObject(expected);
  return data;
}

async function cancelAndDelete(page, request, row, url, headers, dialogName, deleteName) {
  const dialog = page.getByRole('dialog', { name: dialogName });
  await row.getByRole('button', { name: 'Usuń', exact: true }).click();
  await expect(dialog).toBeVisible();
  await dialog.getByRole('button', { name: 'Anuluj', exact: true }).click();
  await expect(dialog).toBeHidden();
  await expect(row).toBeVisible();
  expect((await request.get(url, { headers })).status()).toBe(200);

  await row.getByRole('button', { name: 'Usuń', exact: true }).click();
  await expect(dialog).toBeVisible();
  const deleting = responseFor(page, 'DELETE', url);
  await dialog.getByRole('button', { name: deleteName, exact: true }).click();
  expect((await deleting).status()).toBe(204);
  await expect(dialog).toBeHidden();
  await expect(row).toHaveCount(0);
  expect((await request.get(url, { headers })).status()).toBe(404);
}

test('document: validate file, upload, download privately, edit and delete', async ({ page, request }) => {
  test.setTimeout(90_000);
  const headers = await login(page);
  await openVehicle(page);

  await page.getByRole('button', { name: '+ Dodaj dokument', exact: true }).click();
  await expect(page.getByRole('heading', { name: 'Dodaj dokument', exact: true })).toBeVisible();
  await page.getByLabel('Typ dokumentu *', { exact: true }).selectOption('oc');
  await page.getByLabel('Numer dokumentu', { exact: true }).fill('E2E-OC-001');
  await page.getByLabel('Koszt', { exact: true }).fill('250.00');
  await page.getByLabel('Data wystawienia', { exact: true }).fill('2025-01-01');
  await page.getByLabel('Data ważności', { exact: true }).fill('2030-01-01');
  await page.getByLabel('Notatki', { exact: true }).fill('Dokument syntetyczny E2E');

  const file = page.getByLabel('Plik', { exact: true });
  await file.setInputFiles({
    name: 'flotish-rejected.txt', mimeType: 'text/plain', buffer: Buffer.from('Test E2E'),
  });
  await expect(page.getByRole('alert')).toContainText('Dozwolone formaty plików');
  await expect(file).toHaveValue('');

  // Extension and claimed MIME alone must not be sufficient at the backend.
  await file.setInputFiles({
    name: 'flotish-rejected.png', mimeType: 'image/png', buffer: Buffer.from('not a PNG'),
  });
  const rejecting = responseFor(page, 'POST', '/api/vehicle-documents/');
  await page.getByRole('button', { name: 'Dodaj dokument', exact: true }).click();
  expect((await rejecting).status()).toBe(400);
  await expect(page.getByRole('alert')).toContainText('Zawartość pliku nie odpowiada');
  await expect(page.getByRole('heading', { name: 'Dodaj dokument', exact: true })).toBeVisible();

  await file.setInputFiles({
    name: 'flotish-pw-' + fixture.runId + '.png', mimeType: 'image/png', buffer: PNG,
  });
  const creating = responseFor(page, 'POST', '/api/vehicle-documents/');
  await page.getByRole('button', { name: 'Dodaj dokument', exact: true }).click();
  const created = await creating;
  expect(created.status()).toBe(201);
  const id = (await created.json()).id;
  expect(Number.isInteger(id)).toBe(true);
  const url = '/api/vehicle-documents/' + id + '/';
  const downloadUrl = url + 'download/';
  const data = await apiRecord(request, url, headers, {
    vehicle: fixture.ownVehicleId,
    document_type: 'oc', document_number: 'E2E-OC-001', has_file: true,
  });
  expect(Number(data.cost)).toBe(250);
  expect(data).not.toHaveProperty('file');
  // This independent API request has no bearer token or browser cookies.
  expect([401, 403]).toContain((await request.get(downloadUrl)).status());

  await expectVehicle(page);
  const row = page.locator('.vehicle-service-item').filter({
    has: page.getByText('Numer: E2E-OC-001', { exact: true }),
  });
  await expect(row).toBeVisible();
  const downloading = responseFor(page, 'GET', downloadUrl);
  await row.getByRole('button', { name: 'Otwórz załącznik', exact: true }).click();
  const downloaded = await downloading;
  expect(downloaded.status()).toBe(200);
  expect(downloaded.headers()['content-type']).toContain('image/png');
  expect(downloaded.headers()['cache-control']).toContain('no-store');
  expect(downloaded.headers()['cache-control']).toContain('private');
  expect(downloaded.headers()['content-disposition']).toContain('attachment');
  expect(downloaded.headers()['x-content-type-options']).toBe('nosniff');
  expect((await downloaded.body()).equals(PNG), 'Downloaded bytes equal uploaded PNG').toBe(true);
  await expect(row.getByRole('button', { name: 'Otwórz załącznik', exact: true })).toBeEnabled();
  for (const other of page.context().pages()) {
    if (other !== page) await other.close();
  }

  await row.getByRole('button', { name: 'Edytuj', exact: true }).click();
  await expect(page.getByRole('heading', { name: 'Edytuj dokument', exact: true })).toBeVisible();
  await expect(page.getByLabel('Numer dokumentu', { exact: true })).toHaveValue('E2E-OC-001');
  await page.getByLabel('Koszt', { exact: true }).fill('275.50');
  await page.getByLabel('Notatki', { exact: true }).fill('Zaktualizowany dokument E2E');
  const updating = responseFor(page, 'PUT', url);
  await page.getByRole('button', { name: 'Zapisz zmiany', exact: true }).click();
  expect((await updating).status()).toBe(200);
  await expectVehicle(page);
  await expect(row).toContainText('Zaktualizowany dokument E2E');
  const updated = await apiRecord(request, url, headers, {
    notes: 'Zaktualizowany dokument E2E', has_file: true,
  });
  expect(Number(updated.cost)).toBe(275.50);
  const retained = await request.get(downloadUrl, { headers });
  expect(retained.status()).toBe(200);
  expect((await retained.body()).equals(PNG)).toBe(true);

  await cancelAndDelete(page, request, row, url, headers, 'Usunąć dokument?', 'Usuń dokument');
  expect((await request.get(downloadUrl, { headers })).status()).toBe(404);
  await apiRecord(request, '/api/vehicles/' + fixture.ownVehicleId + '/', headers, {
    registration_number: fixture.ownRegistration,
  });
});

test('service history: create, edit, find, cancel deletion and delete', async ({ page, request }) => {
  test.setTimeout(90_000);
  const headers = await login(page);
  await openVehicle(page);
  await page.getByRole('button', { name: '+ Dodaj wpis', exact: true }).click();
  await expect(page.getByRole('heading', { name: 'Dodaj wpis serwisowy', exact: true })).toBeVisible();
  await expect(page.getByLabel('Pojazd *', { exact: true })).toHaveValue(
    new RegExp(fixture.ownRegistration)
  );
  await page.getByLabel('Data serwisu *', { exact: true }).fill('2025-01-10');
  await page.getByLabel('Rodzaj naprawy / serwisu *', { exact: true }).fill('Wymiana oleju E2E');
  await page.getByLabel('Przebieg', { exact: true }).fill('20000');
  await page.getByLabel('Koszt', { exact: true }).fill('350.00');
  await page.getByLabel('Opis', { exact: true }).fill('Testowy wpis serwisowy');

  const creating = responseFor(page, 'POST', '/api/service-records/');
  await page.getByRole('button', { name: 'Dodaj wpis', exact: true }).click();
  const created = await creating;
  expect(created.status()).toBe(201);
  const id = (await created.json()).id;
  expect(Number.isInteger(id)).toBe(true);
  const url = '/api/service-records/' + id + '/';
  const data = await apiRecord(request, url, headers, {
    vehicle: fixture.ownVehicleId, title: 'Wymiana oleju E2E',
    service_date: '2025-01-10', mileage: 20000,
  });
  expect(Number(data.cost)).toBe(350);

  await expectVehicle(page);
  const row = page.locator('.vehicle-service-item').filter({
    has: page.getByText('Wymiana oleju E2E', { exact: true }),
  });
  await expect(row).toBeVisible();
  await row.getByRole('button', { name: 'Edytuj', exact: true }).click();
  await expect(page.getByRole('heading', { name: 'Edytuj wpis serwisowy', exact: true })).toBeVisible();
  await expect(page.getByLabel('Rodzaj naprawy / serwisu *', { exact: true })).toHaveValue('Wymiana oleju E2E');
  await page.getByLabel('Koszt', { exact: true }).fill('400.25');
  await page.getByLabel('Opis', { exact: true }).fill('Wymiana oleju i filtra E2E');
  const updating = responseFor(page, 'PUT', url);
  await page.getByRole('button', { name: 'Zapisz zmiany', exact: true }).click();
  expect((await updating).status()).toBe(200);
  await expectVehicle(page);
  await expect(row).toContainText('Wymiana oleju i filtra E2E');
  const updated = await apiRecord(request, url, headers, { description: 'Wymiana oleju i filtra E2E' });
  expect(Number(updated.cost)).toBe(400.25);

  // The same record must be available from the global history screen.
  await page.getByRole('navigation').getByRole('button', { name: 'Historia napraw', exact: true }).click();
  await expect(page.getByRole('heading', { name: 'Historia napraw', exact: true })).toBeVisible();
  const search = page.getByRole('searchbox', { name: 'Szukaj w historii serwisowej' });
  const searchResponse = (term) => page.waitForResponse(response => {
    const target = new URL(response.url());
    return target.pathname === '/api/service-records/' &&
      target.searchParams.get('search') === term &&
      response.request().method() === 'GET';
  });
  const missingTerm = 'brak-' + fixture.runId;
  const missing = searchResponse(missingTerm);
  await search.fill(missingTerm);
  expect((await missing).status()).toBe(200);
  await expect(page.getByText('Nie znaleziono wpisów spełniających wybrane kryteria.', { exact: true })).toBeVisible();

  const matching = searchResponse('Wymiana oleju E2E');
  await search.fill('Wymiana oleju E2E');
  expect((await matching).status()).toBe(200);
  const historyRow = page.locator('.service-history-row').filter({
    has: page.getByText('Wymiana oleju E2E', { exact: true }),
  });
  await expect(historyRow).toContainText(fixture.ownRegistration);
  await historyRow.getByText('Wymiana oleju E2E', { exact: true }).click();
  await expectVehicle(page);
  await expect(row).toBeVisible();

  await cancelAndDelete(page, request, row, url, headers, 'Usunąć wpis?', 'Usuń wpis');
  await apiRecord(request, '/api/vehicles/' + fixture.ownVehicleId + '/', headers, {
    registration_number: fixture.ownRegistration,
  });
});
