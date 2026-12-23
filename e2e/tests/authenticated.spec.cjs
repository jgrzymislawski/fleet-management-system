const { test, expect } = require('@playwright/test');
const { createFixture, cleanupFixture, baseURL } = require('../scripts/auth-fixture.cjs');

const REFRESH_COOKIE = 'flotivo_refresh';
let fixture;

test.beforeAll(() => {
  test.setTimeout(60_000);
  fixture = createFixture();
});

test.afterAll(() => {
  test.setTimeout(60_000);
  if (fixture) cleanupFixture(fixture);
});

async function login(page, username = fixture.admin, password = fixture.adminPassword) {
  await page.goto('/login');
  await page.getByLabel('Login', { exact: true }).fill(username);
  await page.getByLabel('Hasło', { exact: true }).fill(password);
  const pending = page.waitForResponse((response) =>
    new URL(response.url()).pathname === '/api/auth/token/' &&
    response.request().method() === 'POST'
  );
  await page.getByRole('button', { name: 'Zaloguj się', exact: true }).click();
  const response = await pending;
  expect(response.status(), 'Login should succeed').toBe(200);
  const body = await response.json();
  expect(typeof body.access).toBe('string');
  expect(body).not.toHaveProperty('refresh');
  await expect(page).toHaveURL(/\/dashboard$/);
  await expect(page.getByRole('heading', { name: 'Pulpit', exact: true })).toBeVisible();
  return body.access;
}

async function refreshCookie(page) {
  const cookies = await page.context().cookies(baseURL + '/api/auth/token/refresh/');
  return cookies.find((cookie) => cookie.name === REFRESH_COOKIE);
}

async function logout(page) {
  const pending = page.waitForResponse((response) =>
    new URL(response.url()).pathname === '/api/auth/token/blacklist/' &&
    response.request().method() === 'POST'
  );
  await page.getByRole('button', { name: 'Wyloguj się', exact: true }).click();
  expect((await pending).status()).toBe(204);
  await expect(page).toHaveURL(/^http:\/\/localhost:5174\/(?:login)?$/);
  await expect.poll(async () => Boolean(await refreshCookie(page))).toBe(false);
}

async function openAccount(page) {
  await page.getByRole('navigation').getByRole('button', { name: 'Moje konto', exact: true }).click();
  await expect(page.getByRole('heading', { name: 'Moje konto', exact: true })).toBeVisible();
}

function bearer(access) {
  return { Authorization: 'Bearer ' + access };
}

test('admin signs in, sees only own organization and opens admin panel', async ({ page, request }) => {
  const access = await login(page);
  await expect(page.getByText(fixture.ownRegistration, { exact: true })).toBeVisible();
  await expect(page.getByText(fixture.foreignRegistration, { exact: true })).toHaveCount(0);

  const cookie = await refreshCookie(page);
  expect(Boolean(cookie), 'Refresh cookie must exist').toBe(true);
  expect(cookie.httpOnly).toBe(true);
  expect(cookie.sameSite).toBe('Lax');
  expect(await page.evaluate(() => ({
    storedAccess: localStorage.getItem('access_token'),
    storedRefresh: localStorage.getItem('refresh_token'),
    sessionAccess: sessionStorage.getItem('access_token'),
    sessionRefresh: sessionStorage.getItem('refresh_token'),
  }))).toEqual({
    storedAccess: null, storedRefresh: null, sessionAccess: null, sessionRefresh: null,
  });

  expect((await request.get('/api/vehicles/' + fixture.ownVehicleId + '/', {
    headers: bearer(access),
  })).status()).toBe(200);
  expect((await request.get('/api/vehicles/' + fixture.foreignVehicleId + '/', {
    headers: bearer(access),
  })).status()).toBe(404);

  await openAccount(page);
  await expect(page.getByText(fixture.admin, { exact: true })).toBeVisible();
  await expect(page.getByText(fixture.organization, { exact: true })).toBeVisible();
  await page.getByRole('button', { name: 'Otwórz panel administracyjny', exact: true }).click();
  await expect(page).toHaveURL(/\/admin-panel$/);
  await expect(page.getByRole('heading', { name: 'Administracja', exact: true })).toBeVisible();
});

test('reloading the dashboard restores the session and rotates the refresh cookie', async ({ page }) => {
  await login(page);
  const before = await refreshCookie(page);
  expect(Boolean(before)).toBe(true);
  const pending = page.waitForResponse((response) =>
    new URL(response.url()).pathname === '/api/auth/token/refresh/' &&
    response.request().method() === 'POST'
  );
  await page.reload();
  expect((await pending).status()).toBe(200);
  await expect(page).toHaveURL(/\/dashboard$/);
  await expect(page.getByText(fixture.ownRegistration, { exact: true })).toBeVisible();
  const after = await refreshCookie(page);
  expect(Boolean(after)).toBe(true);
  // Compare only a boolean; never print token contents in assertions.
  expect(after.value !== before.value, 'Refresh token must rotate').toBe(true);
});

test('UI logout revokes both tokens and prevents session restoration', async ({ page, request }) => {
  const access = await login(page);
  const cookie = await refreshCookie(page);
  expect(Boolean(cookie)).toBe(true);
  expect((await request.get('/api/auth/me/', { headers: bearer(access) })).status()).toBe(200);

  await logout(page);
  expect((await request.get('/api/auth/me/', { headers: bearer(access) })).status()).toBe(401);

  // Replay only this test's own, now-revoked refresh credential in an isolated API context.
  expect((await request.get('/api/auth/csrf/')).status()).toBe(200);
  const csrf = (await request.storageState()).cookies.find((item) => item.name === 'csrftoken');
  expect(Boolean(csrf)).toBe(true);
  const replay = await request.post('/api/auth/token/refresh/', {
    headers: {
      Cookie: `csrftoken=${csrf.value}; ${REFRESH_COOKIE}=${cookie.value}`,
      'X-CSRFToken': csrf.value,
    },
    data: {},
  });
  expect(replay.status()).toBe(401);

  await page.goto('/dashboard');
  await expect(page).toHaveURL(/\/login$/);
  await expect(page.getByRole('heading', { name: 'Zaloguj się', exact: true })).toBeVisible();
});

test('logging out of one browser session keeps a separate login active', async ({ page, browser }) => {
  await login(page);
  const second = await browser.newContext({ baseURL });
  try {
    const otherPage = await second.newPage();
    await login(otherPage);
    await logout(page);
    const pending = otherPage.waitForResponse((response) =>
      new URL(response.url()).pathname === '/api/auth/token/refresh/' &&
      response.request().method() === 'POST'
    );
    await otherPage.reload();
    expect((await pending).status()).toBe(200);
    await expect(otherPage).toHaveURL(/\/dashboard$/);
    await expect(otherPage.getByText(fixture.ownRegistration, { exact: true })).toBeVisible();
  } finally {
    await second.close();
  }
});

test('limited member cannot open driver data or administration', async ({ page, request }) => {
  const access = await login(page, fixture.member, fixture.memberPassword);
  await expect(page.getByText(fixture.ownRegistration, { exact: true })).toBeVisible();
  await expect(page.getByRole('navigation').getByRole('button', {
    name: 'Kierowcy', exact: true,
  })).toHaveCount(0);

  expect((await request.get('/api/drivers/', { headers: bearer(access) })).status()).toBe(403);
  expect((await request.get('/api/admin/users/', { headers: bearer(access) })).status()).toBe(403);

  await page.goto('/drivers');
  await expect(page).toHaveURL(/\/vehicles$/);
  await page.goto('/admin-panel');
  await expect(page).toHaveURL(/\/account$/);
  await expect(page.getByRole('heading', { name: 'Moje konto', exact: true })).toBeVisible();
  await expect(page.getByText(fixture.member, { exact: true })).toBeVisible();
  await expect(page.getByRole('button', {
    name: 'Otwórz panel administracyjny', exact: true,
  })).toHaveCount(0);
});
