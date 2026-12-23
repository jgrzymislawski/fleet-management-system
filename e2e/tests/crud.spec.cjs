const { test, expect } = require('@playwright/test');
const { createFixture, cleanupFixture } = require('../scripts/auth-fixture.cjs');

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
    new URL(response.url()).pathname === pathname &&
    response.request().method() === method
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

async function openList(page, name, path) {
  await page.getByRole('navigation').getByRole('button', { name, exact: true }).click();
  await expect(page).toHaveURL(new RegExp('/' + path + '$'));
  await expect(page.getByRole('heading', { name, exact: true })).toBeVisible();
}

async function rowAction(page, row, menu, action) {
  const trigger = row.getByRole('button', { name: menu, exact: true });
  await trigger.scrollIntoViewIfNeeded();
  await trigger.click();
  const controls = await trigger.getAttribute('aria-controls');
  // The vehicle menu now lives outside the scrollable table.
  const scope = controls ? page.locator('#' + controls) : row;
  const button = scope.getByRole('button', { name: action, exact: true });
  await expect(button).toBeVisible();
  await button.click();
}

async function apiRecord(request, url, headers, expected) {
  const response = await request.get(url, { headers });
  expect(response.status()).toBe(200);
  expect(await response.json()).toMatchObject(expected);
}

test('vehicle: create, view, edit, cancel deletion and delete', async ({ page, request }) => {
  test.setTimeout(60_000);
  const headers = await login(page);
  const registration = 'PW' + fixture.runId.slice(0, 8).toUpperCase();

  await openList(page, 'Pojazdy', 'vehicles');
  await page.getByRole('button', { name: '+ Dodaj pojazd', exact: true }).click();
  await expect(page.getByRole('heading', { name: 'Dodaj pojazd', exact: true })).toBeVisible();
  await page.getByLabel('Marka *', { exact: true }).fill('Ford');
  await page.getByLabel('Model *', { exact: true }).fill('Mondeo E2E');
  await page.getByLabel('Numer rejestracyjny *', { exact: true }).fill(registration);
  await page.getByLabel('Rok produkcji *', { exact: true }).fill('2022');
  await page.getByLabel('Przebieg *', { exact: true }).fill('12000');
  await page.getByLabel('Rodzaj paliwa', { exact: true }).selectOption('petrol');
  await page.getByLabel('Spółka', { exact: true }).selectOption({ label: 'E2E Company A' });

  const creating = responseFor(page, 'POST', '/api/vehicles/');
  await page.getByRole('button', { name: 'Dodaj pojazd', exact: true }).click();
  const created = await creating;
  expect(created.status()).toBe(201);
  const id = (await created.json()).id;
  expect(Number.isInteger(id)).toBe(true);
  const url = '/api/vehicles/' + id + '/';
  await apiRecord(request, url, headers, {
    brand: 'Ford', model: 'Mondeo E2E', registration_number: registration,
    year: 2022, mileage: 12000,
  });

  await expect(page).toHaveURL(/\/vehicles$/);
  const row = page.locator('.vehicles-table-row-bulk').filter({
    has: page.getByText(registration, { exact: true }),
  });
  await expect(row).toBeVisible();
  const actions = row.getByRole('button', { name: 'Akcje pojazdu', exact: true });
  await actions.scrollIntoViewIfNeeded();
  await actions.click();
  const menu = page.locator('#' + await actions.getAttribute('aria-controls'));
  await expect(menu.getByRole('button', { name: 'Szczegóły', exact: true })).toBeVisible();
  await expect(actions).toHaveAttribute('aria-expanded', 'true');
  await page.keyboard.press('Escape');
  await expect(menu).toHaveCount(0);
  await expect(actions).toHaveAttribute('aria-expanded', 'false');
  await expect(actions).toBeFocused();
  await actions.click();
  await expect(menu).toBeVisible();
  await page.getByRole('heading', { name: 'Pojazdy', exact: true }).click();
  await expect(menu).toHaveCount(0);
  await rowAction(page, row, 'Akcje pojazdu', 'Szczegóły');
  await expect(page.getByRole('heading', { name: 'Ford Mondeo E2E', exact: true })).toBeVisible();
  await expect(page.locator('.vehicle-details-subtitle')).toContainText(registration);
  await page.getByRole('button', { name: 'Edytuj pojazd', exact: true }).click();
  await expect(page.getByRole('heading', { name: 'Edytuj pojazd', exact: true })).toBeVisible();
  await expect(page.getByLabel('Model *', { exact: true })).toHaveValue('Mondeo E2E');
  await page.getByLabel('Model *', { exact: true }).fill('Mondeo E2E Plus');
  await page.getByLabel('Przebieg *', { exact: true }).fill('13500');

  const updating = responseFor(page, 'PUT', url);
  await page.getByRole('button', { name: 'Zapisz zmiany', exact: true }).click();
  expect((await updating).status()).toBe(200);
  await expect(page).toHaveURL(new RegExp('/vehicles/' + id + '$'));
  await expect(page.getByRole('heading', { name: 'Ford Mondeo E2E Plus', exact: true })).toBeVisible();
  await apiRecord(request, url, headers, {
    model: 'Mondeo E2E Plus', mileage: 13500, registration_number: registration,
  });

  await openList(page, 'Pojazdy', 'vehicles');
  await expect(row).toContainText('Mondeo E2E Plus');
  await rowAction(page, row, 'Akcje pojazdu', 'Usuń');
  const dialog = page.getByRole('dialog', { name: 'Usunąć pojazd?' });
  await expect(dialog).toBeVisible();
  await dialog.getByRole('button', { name: 'Anuluj', exact: true }).click();
  await expect(dialog).toBeHidden();
  await expect(row).toBeVisible();
  await apiRecord(request, url, headers, { id });

  await rowAction(page, row, 'Akcje pojazdu', 'Usuń');
  await expect(dialog).toBeVisible();
  const deleting = responseFor(page, 'DELETE', url);
  await dialog.getByRole('button', { name: 'Usuń pojazd', exact: true }).click();
  expect((await deleting).status()).toBe(204);
  await expect(dialog).toBeHidden();
  await expect(row).toHaveCount(0);
  expect((await request.get(url, { headers })).status()).toBe(404);

  // The other vehicle in this organization must still exist.
  await apiRecord(request, '/api/vehicles/' + fixture.ownVehicleId + '/', headers, {
    registration_number: fixture.ownRegistration,
  });
});

test('driver: create, view, edit, cancel deletion and delete', async ({ page, request }) => {
  test.setTimeout(60_000);
  const headers = await login(page);
  const firstName = 'Jan';
  const lastName = 'Testowy';
  const editedName = 'Sprawdzony';

  await openList(page, 'Kierowcy', 'drivers');
  await page.getByRole('button', { name: '+ Dodaj kierowcę', exact: true }).click();
  await expect(page.getByRole('heading', { name: 'Dodaj kierowcę', exact: true })).toBeVisible();
  await page.getByLabel('Imię *', { exact: true }).fill(firstName);
  await page.getByLabel('Nazwisko *', { exact: true }).fill(lastName);
  await page.getByLabel('Numer telefonu', { exact: true }).fill('500600123');

  const creating = responseFor(page, 'POST', '/api/drivers/');
  await page.getByRole('button', { name: 'Dodaj kierowcę', exact: true }).click();
  const created = await creating;
  expect(created.status()).toBe(201);
  const id = (await created.json()).id;
  expect(Number.isInteger(id)).toBe(true);
  const url = '/api/drivers/' + id + '/';
  await apiRecord(request, url, headers, {
    first_name: firstName, last_name: lastName, phone_number: '500600123',
  });

  await expect(page).toHaveURL(/\/drivers$/);
  const findDriver = (name) => page.locator('.drivers-table-row-bulk')
    .filter({ has: page.getByText(firstName, { exact: true }) })
    .filter({ has: page.getByText(name, { exact: true }) });
  await expect(findDriver(lastName)).toBeVisible();
  await rowAction(page, findDriver(lastName), 'Akcje kierowcy', 'Szczegóły');
  await expect(page.getByRole('heading', { name: firstName + ' ' + lastName, exact: true })).toBeVisible();
  await page.getByRole('button', { name: 'Edytuj kierowcę', exact: true }).click();
  await expect(page.getByRole('heading', { name: 'Edytuj kierowcę', exact: true })).toBeVisible();
  await expect(page.getByLabel('Nazwisko *', { exact: true })).toHaveValue(lastName);
  await page.getByLabel('Nazwisko *', { exact: true }).fill(editedName);
  await page.getByLabel('Numer telefonu', { exact: true }).fill('500600124');

  const updating = responseFor(page, 'PUT', url);
  await page.getByRole('button', { name: 'Zapisz zmiany', exact: true }).click();
  expect((await updating).status()).toBe(200);
  await expect(page).toHaveURL(new RegExp('/drivers/' + id + '$'));
  await expect(page.getByRole('heading', { name: firstName + ' ' + editedName, exact: true })).toBeVisible();
  await apiRecord(request, url, headers, {
    first_name: firstName, last_name: editedName, phone_number: '500600124',
  });

  await openList(page, 'Kierowcy', 'drivers');
  const row = findDriver(editedName);
  await expect(row).toBeVisible();
  await expect(findDriver(lastName)).toHaveCount(0);
  await rowAction(page, row, 'Akcje kierowcy', 'Usuń');
  const dialog = page.getByRole('dialog', { name: 'Usunąć kierowcę?' });
  await expect(dialog).toBeVisible();
  await dialog.getByRole('button', { name: 'Anuluj', exact: true }).click();
  await expect(dialog).toBeHidden();
  await expect(row).toBeVisible();
  await apiRecord(request, url, headers, { id });

  await rowAction(page, row, 'Akcje kierowcy', 'Usuń');
  await expect(dialog).toBeVisible();
  const deleting = responseFor(page, 'DELETE', url);
  await dialog.getByRole('button', { name: 'Usuń kierowcę', exact: true }).click();
  expect((await deleting).status()).toBe(204);
  await expect(dialog).toBeHidden();
  await expect(row).toHaveCount(0);
  expect((await request.get(url, { headers })).status()).toBe(404);

  const existing = page.locator('.drivers-table-row-bulk')
    .filter({ has: page.getByText('E2E', { exact: true }) })
    .filter({ has: page.getByText('Driver', { exact: true }) });
  await expect(existing).toBeVisible();
});
