const { test, expect } = require('@playwright/test');
const { randomUUID } = require('node:crypto');

test('API readiness endpoint returns OK', async ({ request }) => {
  const response = await request.get('/api/health/ready/');
  expect(response.status()).toBe(200);
  expect(await response.json()).toMatchObject({ status: 'ok' });
});

test('home page and navigation to the offer', async ({ page }) => {
  await page.goto('/');
  await expect(page.getByRole('heading', { name: 'Strona główna', exact: true })).toBeVisible();
  await page.getByRole('button', { name: 'Poznaj możliwości', exact: true }).click();
  await expect(page).toHaveURL(/\/oferta$/);
  await expect(page.getByRole('heading', { name: 'Wszystko, czego potrzebujesz do zarządzania flotą.' })).toBeVisible();
});

test('preview page navigates to login', async ({ page }) => {
  await page.goto('/podglad');
  await expect(page.getByRole('heading', { name: 'Zobacz, jak wygląda system.' })).toBeVisible();
  await page.getByRole('main').getByRole('button', { name: 'Zaloguj się', exact: true }).click();
  await expect(page).toHaveURL(/\/login$/);
  await expect(page.getByRole('heading', { name: 'Zaloguj się', exact: true })).toBeVisible();
});

for (const [path, title] of [
  ['/regulamin', 'Regulamin serwisu Flotish'],
  ['/polityka-prywatnosci', 'Polityka prywatności Flotish'],
  ['/cookies', 'Informacja o plikach cookies i podobnych technologiach Flotish'],
]) {
  test(`legal document: ${path}`, async ({ page }) => {
    await page.goto(path);
    await expect(page.getByRole('heading', { name: title, exact: true })).toBeVisible();
  });
}

test('login form requires credentials', async ({ page }) => {
  await page.goto('/login');
  const login = page.getByLabel('Login', { exact: true });
  const password = page.getByLabel('Hasło', { exact: true });
  await expect(login).toBeVisible();
  await expect(password).toHaveAttribute('type', 'password');
  await page.getByRole('button', { name: 'Zaloguj się', exact: true }).click();
  await expect(login).toBeFocused();
  expect(await login.evaluate((element) => element.validity.valueMissing)).toBe(true);
  await expect(page).toHaveURL(/\/login$/);
});

test('incorrect login is rejected by the backend and displayed in Polish', async ({ page }) => {
  await page.goto('/login');
  await page.getByLabel('Login', { exact: true }).fill(`e2e-unknown-${randomUUID()}`);
  await page.getByLabel('Hasło', { exact: true }).fill('NotARealAccountPassword!');
  const loginResponse = page.waitForResponse((response) =>
    new URL(response.url()).pathname === '/api/auth/token/' &&
    response.request().method() === 'POST'
  );
  await page.getByRole('button', { name: 'Zaloguj się', exact: true }).click();
  expect((await loginResponse).status()).toBe(401);
  await expect(page.getByRole('alert')).toHaveText('Nieprawidłowy login lub hasło.');
  await expect(page).toHaveURL(/\/login$/);
});

test('contact form validates short messages without sending email', async ({ page }) => {
  let submissions = 0;
  page.on('request', (request) => {
    if (new URL(request.url()).pathname === '/api/contact/' && request.method() === 'POST') {
      submissions += 1;
    }
  });
  await page.goto('/dolacz');
  await expect(page.getByRole('heading', { name: 'Skontaktuj się z nami' })).toBeVisible();
  await page.getByLabel('Imię i nazwisko *', { exact: true }).fill('Flotish E2E');
  await page.getByLabel('Adres e-mail *', { exact: true }).fill('e2e@example.invalid');
  await page.getByLabel('Wiadomość *', { exact: true }).fill('Test');
  await page.getByRole('button', { name: 'Wyślij zgłoszenie', exact: true }).click();
  await expect(page.getByRole('alert')).toHaveText('Wiadomość musi mieć co najmniej 10 znaków.');
  expect(submissions).toBe(0);
});

for (const path of ['/dashboard', '/vehicles', '/drivers', '/admin-panel']) {
  test(`unauthenticated access redirects to login: ${path}`, async ({ page }) => {
    await page.goto(path);
    await expect(page).toHaveURL(/\/login$/);
    await expect(page.getByRole('heading', { name: 'Zaloguj się', exact: true })).toBeVisible();
  });
}

test('unknown route shows the not-found page', async ({ page }) => {
  await page.goto('/e2e-nonexistent-page');
  await expect(page.getByRole('heading', { name: 'Nie znaleziono strony', exact: true })).toBeVisible();
  await page.getByRole('link', { name: 'Wróć na stronę główną' }).click();
  await expect(page).toHaveURL('http://localhost:5174/');
});

test.describe('mobile login', () => {
  test.use({
    viewport: { width: 390, height: 844 },
    isMobile: true,
    hasTouch: true,
    deviceScaleFactor: 2,
  });

  test('login controls fit the mobile viewport without horizontal scrolling', async ({ page }) => {
    await page.goto('/login');
    await expect(page.getByRole('heading', { name: 'Zaloguj się', exact: true })).toBeVisible();
    await expect(page.getByLabel('Login', { exact: true })).toBeVisible();
    await expect(page.getByLabel('Hasło', { exact: true })).toBeVisible();
    await expect(page.getByRole('button', { name: 'Zaloguj się', exact: true })).toBeVisible();
    await expect.poll(() => page.evaluate(() =>
      document.documentElement.scrollWidth - document.documentElement.clientWidth
    )).toBeLessThanOrEqual(1);
  });
});
