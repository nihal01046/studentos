import assert from 'node:assert/strict';
import { createRequire } from 'node:module';

const require = createRequire(import.meta.url);
const { chromium } = require('playwright-core');

const FRONTEND = process.env.STUDENTOS_FRONTEND_URL || 'http://localhost:3000';

async function launchBrowser() {
  for (const channel of ['chrome', 'msedge']) {
    try {
      return await chromium.launch({ channel, headless: true });
    } catch {}
  }
  return await chromium.launch({ headless: true });
}

async function main() {
  const browser = await launchBrowser();
  const context = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  const page = await context.newPage();

  const pageErrors = [];
  const consoleErrors = [];
  const httpErrors = [];

  page.on('pageerror', (err) => pageErrors.push(err.message));
  page.on('console', (msg) => {
    if (msg.type() === 'error') {
      const txt = msg.text();
      if (!txt.includes('status of 404')) {
        consoleErrors.push(txt);
      }
    }
  });
  page.on('response', (res) => {
    if (res.status() >= 400 && !res.url().includes('/favicon.ico')) {
      httpErrors.push(`${res.status()} ${res.request().method()} ${res.url()}`);
    }
  });

  const ts = Date.now();
  const email = `skills_pw_${ts}@college.edu`;
  const password = 'StrongPassword123!';

  try {
    // 1. Register & login
    await page.goto(`${FRONTEND}/register`, { waitUntil: 'networkidle' });
    await page.fill('input[name="firstName"]', 'Skills');
    await page.fill('input[name="lastName"]', 'Tester');
    await page.fill('input[name="email"]', email);
    await page.fill('input[name="password"]', password);
    await page.fill('input[name="passwordConfirm"]', password);
    await Promise.all([page.waitForURL('**/login**'), page.click('button[type="submit"]')]);

    await page.fill('input[name="email"]', email);
    await page.fill('input[name="password"]', password);
    await Promise.all([page.waitForURL('**/dashboard**'), page.click('button[type="submit"]')]);
    await page.waitForLoadState('networkidle');

    // 2. Navigate to /skills and confirm zero crash + full skill catalog loaded
    await page.goto(`${FRONTEND}/skills`, { waitUntil: 'networkidle' });
    await page.waitForSelector('#add-skill-select', { timeout: 10000 });
    const optionsCount = await page.locator('#add-skill-select option').count();
    assert(optionsCount > 10, `Expected >10 skills in catalog dropdown, got ${optionsCount}`);

    // 3. Add Python skill
    await page.selectOption('#add-skill-select', 'python');
    const [putSkillRes] = await Promise.all([
      page.waitForResponse((r) => r.url().includes('/api/v1/skills/mine') && r.request().method() === 'PUT' && r.status() === 200),
      page.click('button:has-text("Add Skill")'),
    ]);
    assert.equal(putSkillRes.status(), 200);
    await page.waitForSelector('button[aria-label="Remove Python"]', { timeout: 10000 });
    const dropdownValAfterAdd = await page.locator('#add-skill-select').inputValue();
    assert.equal(dropdownValAfterAdd, '', 'Expected add-skill-select to reset after adding skill');

    // 4. Switch to Skill Gaps Matrix tab & select Backend Developer
    await page.click('button:has-text("Skill Gaps Matrix")');
    await page.waitForSelector('#target-role-select', { timeout: 10000 });
    const [goalRes] = await Promise.all([
      page.waitForResponse((r) => r.url().includes('/api/v1/careers/goal') && r.request().method() === 'PUT' && r.status() === 200),
      page.selectOption('#target-role-select', 'backend-developer'),
    ]);
    assert.equal(goalRes.status(), 200);
    await page.waitForSelector('table tbody tr', { timeout: 10000 });
    const rowsCount = await page.locator('table tbody tr').count();
    assert(rowsCount >= 5, `Expected multiple requirement rows for Backend Developer, got ${rowsCount}`);

    // 5. Switch to Readiness tab & record daily snapshot
    await page.click('button:has-text("Readiness (")');
    const [snapRes] = await Promise.all([
      page.waitForResponse((r) => r.url().includes('/api/v1/readiness/snapshot') && r.request().method() === 'POST' && r.status() === 200),
      page.click('button:has-text("Record Daily Snapshot")'),
    ]);
    assert.equal(snapRes.status(), 200);
    assert((await page.innerText('body')).includes('snapshot saved successfully'));

    // 6. Switch back to My Skills & delete Python
    await page.click('button:has-text("My Skills (")');
    const [delRes] = await Promise.all([
      page.waitForResponse((r) => r.url().includes('/api/v1/skills/mine/python') && r.request().method() === 'DELETE' && r.status() === 204),
      page.click('button[aria-label="Remove Python"]'),
    ]);
    assert.equal(delRes.status(), 204);

    // 7. Mobile (390px) navigation & horizontal overflow check
    await page.setViewportSize({ width: 390, height: 844 });
    await page.goto(`${FRONTEND}/dashboard`, { waitUntil: 'networkidle' });
    await Promise.all([
      page.waitForURL('**/skills**', { timeout: 10000 }),
      page.click('nav[aria-label="Mobile Navigation"] a[href="/skills"]'),
    ]);
    await page.waitForLoadState('networkidle');
    const hasOverflowMobile = await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth);
    assert.equal(hasOverflowMobile, false, 'Expected zero horizontal overflow on /skills at 390px');

    assert.deepEqual(pageErrors, [], `Unexpected pageErrors: ${pageErrors.join(' | ')}`);
    assert.deepEqual(consoleErrors, [], `Unexpected consoleErrors: ${consoleErrors.join(' | ')}`);
    assert.deepEqual(httpErrors, [], `Unexpected httpErrors: ${httpErrors.join(' | ')}`);

    console.log(JSON.stringify({
      status: 'PASS',
      catalogOptions: optionsCount - 1,
      backendDevGapRows: rowsCount,
      mobileOverflow: hasOverflowMobile,
    }, null, 2));
  } finally {
    await context.close();
    await browser.close();
  }
}

main().catch((err) => {
  console.error('SKILLS PLAYWRIGHT FAILED:', err);
  process.exit(1);
});
