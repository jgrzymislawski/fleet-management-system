# Flotish end-to-end tests

These Playwright tests target only the isolated local environment at
`http://localhost:5174`. Start that environment before running the tests.
Do not point these tests at the public production service.

## Install on Windows

Run these commands in this directory (the separate `e2e` package):

```powershell
npm.cmd install --save-dev --save-exact @playwright/test
npx.cmd playwright install chromium
```

Commit the generated package-lock.json and updated package.json along with the
test source to keep the tool version reproducible.

## Run

```powershell
npm.cmd test
npm.cmd run report
```

For interactive debugging, use `npm.cmd run test:ui`.
The HTML report, failure screenshots and traces are ignored by Git.

The initial suite checks public navigation, legal pages, API readiness,
login rejection, protected route redirects, client-side contact validation and
mobile login layout. It does not create user accounts or submit actual contact
messages. Authenticated CRUD, role isolation and file downloads are a separate
next phase.
