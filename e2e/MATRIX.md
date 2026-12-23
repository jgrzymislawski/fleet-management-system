# Flotish multi-browser E2E

Only use the isolated local checkout named `flotish-test`, with the frontend
on `http://localhost:5174` and the backend bound to port 8001. Keep its
Docker Compose services running. Never use a production account or database.

Install additional browsers if needed:

```powershell
npx.cmd playwright install firefox webkit
```

From the `e2e` directory, run the complete matrix (78 scenarios):

```powershell
node .\scripts\run-matrix.cjs
```

To run only one or two of the browsers, name them explicitly:

```powershell
node .\scripts\run-matrix.cjs firefox webkit
```

Each browser is run in two sequential batches (20 and 6 tests). There is a
65-second pause before every batch to respect the backend's 10/minute
login-IP throttle. There are no changes to application settings, and no
Redis cache is cleared. Do not log into the test application or launch
another test runner while the matrix runs.

The runner preserves an HTML report, JSON result, and failure artifacts for
each batch in a separate timestamped directory under `playwright-matrix/`.
It also writes `summary.json` and returns a nonzero exit code for a failed,
skipped, flaky, missing, or incomplete batch. This directory is ignored by Git.

Open a single batch's HTML report with:

```powershell
npx.cmd playwright show-report ".\playwright-matrix\<run>\<browser>\<batch>\html"
```

The standard Chromium-only Playwright configuration is kept for targeted
development runs, for example `npx.cmd playwright test tests/crud.spec.cjs`.
Use the matrix runner for complete suites because of login throttling.
