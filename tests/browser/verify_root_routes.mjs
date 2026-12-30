import assert from 'node:assert/strict';
import fs from 'node:fs';
import { createRequire } from 'node:module';

const require = createRequire(import.meta.url);
const { chromium } = require('playwright-core');

const BACKEND_URL = process.env.STUDENTOS_BACKEND_URL || 'http://127.0.0.1:8000';

async function launchBrowser() {
  for (const channel of ['chrome', 'msedge']) {
    try {
      return await chromium.launch({ channel, headless: true });
    } catch {
      // Try next available installed Chromium browser
    }
  }
  return await chromium.launch({ headless: true });
}

async function main() {
  const browser = await launchBrowser();
  const context = await browser.newContext({ acceptDownloads: true });
  const page = await context.newPage();

  const results = [];

  try {
    // 1. Navigate to http://127.0.0.1:8000/
    {
      const resp = await page.goto(`${BACKEND_URL}/`, { waitUntil: 'networkidle' });
      assert(resp, 'Expected HTTP response from /');
      assert.equal(resp.status(), 200, `Expected HTTP 200 on /, got ${resp.status()}`);

      const bodyText = (await page.innerText('body')).trim();
      assert(!bodyText.includes('Page not found'), 'Django 404 page still shown on /');
      assert(!bodyText.includes('Using the URLconf defined'), 'Django URLconf debug 404 shown on /');
      assert(bodyText.includes('API is running successfully'), `Expected status message on /, got: ${bodyText}`);

      const payload = JSON.parse(bodyText);
      assert.equal(payload.success, true);
      assert.equal(payload.message, 'API is running successfully');
      assert.equal(payload.data.status, 'ok');
      assert.equal(payload.data.service, 'GO StudentOS API');
      results.push({ endpoint: '/', status: resp.status(), detail: payload.message });
    }

    // 2. Navigate to http://127.0.0.1:8000/api/docs/
    {
      const serverErrors = [];
      const onResp = (res) => {
        if (res.url().startsWith(BACKEND_URL) && res.status() >= 400) {
          serverErrors.push(`${res.status()} ${res.url()}`);
        }
      };
      page.on('response', onResp);
      const resp = await page.goto(`${BACKEND_URL}/api/docs/`, { waitUntil: 'networkidle' });
      page.off('response', onResp);

      assert(resp, 'Expected HTTP response from /api/docs/');
      assert.equal(resp.status(), 200, `Expected HTTP 200 on /api/docs/, got ${resp.status()}`);
      await page.waitForSelector('#swagger-ui', { state: 'attached', timeout: 10000 });

      const bodyText = await page.innerText('body');
      assert(!bodyText.includes('Page not found'), '404 rendered on /api/docs/');
      assert(!bodyText.includes('Server Error'), '500 rendered on /api/docs/');
      assert.equal(serverErrors.length, 0, `Backend errors on /api/docs/: ${serverErrors.join(', ')}`);

      const title = await page.title();
      results.push({ endpoint: '/api/docs/', status: resp.status(), detail: `Swagger UI loaded (title="${title}")` });
    }

    // 3. Navigate to http://127.0.0.1:8000/api/schema/
    {
      let schemaStatus = null;
      const onResp = (res) => {
        if (res.url().startsWith(`${BACKEND_URL}/api/schema/`)) {
          schemaStatus = res.status();
        }
      };
      page.on('response', onResp);
      const downloadPromise = page.waitForEvent('download', { timeout: 10000 });
      await page.goto(`${BACKEND_URL}/api/schema/`).catch((err) => {
        if (!String(err.message).includes('Download is starting')) {
          throw err;
        }
      });
      const download = await downloadPromise;
      page.off('response', onResp);

      assert.equal(schemaStatus, 200, `Expected HTTP 200 on /api/schema/, got ${schemaStatus}`);
      const dlPath = await download.path();
      const schemaText = fs.readFileSync(dlPath, 'utf-8');
      assert(schemaText.includes('openapi:'), 'Missing openapi: header in /api/schema/');
      assert(schemaText.includes('GO StudentOS API'), 'Missing GO StudentOS API title in /api/schema/');
      assert(schemaText.includes('/api/v1/auth/csrf/'), 'Missing /api/v1/ paths in /api/schema/');
      results.push({ endpoint: '/api/schema/', status: schemaStatus, detail: `OpenAPI YAML (${schemaText.length} bytes)` });
    }

    // 4. Test safe unauthenticated /api/v1/... endpoint (/api/v1/auth/csrf/)
    {
      const resp = await page.goto(`${BACKEND_URL}/api/v1/auth/csrf/`, { waitUntil: 'networkidle' });
      assert(resp, 'Expected HTTP response from /api/v1/auth/csrf/');
      assert.equal(resp.status(), 200, `Expected HTTP 200 on /api/v1/auth/csrf/, got ${resp.status()}`);

      const bodyText = (await page.innerText('body')).trim();
      const payload = JSON.parse(bodyText);
      assert.equal(payload.success, true);
      assert(typeof payload.data.csrfToken === 'string' && payload.data.csrfToken.length > 0, 'Expected non-empty csrfToken');
      results.push({ endpoint: '/api/v1/auth/csrf/', status: resp.status(), detail: 'csrfToken returned successfully' });
    }

    console.log('ALL PLAYWRIGHT CHECKS PASSED:');
    console.log(JSON.stringify(results, null, 2));
  } finally {
    await context.close();
    await browser.close();
  }
}

main().catch((err) => {
  console.error('PLAYWRIGHT VERIFICATION FAILED:', err);
  process.exit(1);
});
