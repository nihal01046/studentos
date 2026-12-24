import assert from 'node:assert/strict';
import { createRequire } from 'node:module';

const require = createRequire(import.meta.url);
const { chromium } = require('playwright-core');

const FRONTEND = process.env.STUDENTOS_FRONTEND_URL || 'http://localhost:3000';
const BACKEND = process.env.STUDENTOS_BACKEND_URL || 'http://127.0.0.1:8000';

const VIEWPORTS = [
  { name: 'mobile', width: 390, height: 844 },
  { name: 'tablet', width: 820, height: 1180 },
  { name: 'desktop', width: 1440, height: 900 },
];

async function launchBrowser() {
  for (const channel of ['chrome', 'msedge']) {
    try {
      return await chromium.launch({ channel, headless: true });
    } catch {}
  }
  return await chromium.launch({ headless: true });
}

async function checkResponsiveNoOverflow(page, routeLabel, report) {
  for (const vp of VIEWPORTS) {
    await page.setViewportSize({ width: vp.width, height: vp.height });
    await page.waitForTimeout(150);
    const overflow = await page.evaluate(() => {
      return {
        scrollWidth: document.documentElement.scrollWidth,
        innerWidth: window.innerWidth,
        hasOverflow: document.documentElement.scrollWidth > window.innerWidth + 1,
      };
    });
    assert(
      !overflow.hasOverflow,
      `Horizontal overflow on ${routeLabel} at ${vp.width}px (${overflow.scrollWidth} > ${overflow.innerWidth})`
    );
  }
  await page.setViewportSize({ width: 1440, height: 900 });
  report.push(`${routeLabel} responsive (390/820/1440): PASS`);
}

async function main() {
  const browser = await launchBrowser();
  const context = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  const page = await context.newPage();

  const consoleErrors = [];
  const pageErrors = [];
  const unexpected500s = [];

  let allowIntentional403 = false;

  page.on('pageerror', (err) => pageErrors.push(err.message));
  page.on('console', (msg) => {
    if (msg.type() === 'error') {
      const txt = msg.text();
      if (allowIntentional403 && txt.includes('status of 403')) {
        return;
      }
      // Expected intentional 400/404/503 test probes are explicitly verified by status; fail on React/runtime/unexpected 403 errors
      if (!txt.includes('status of 404') && !txt.includes('status of 503') && !txt.includes('status of 400') && !txt.includes('status of 401')) {
        consoleErrors.push(txt);
      }
    }
  });
  page.on('response', (res) => {
    if (res.status() >= 500 && !res.url().includes('/api/v1/dsa/submissions') && !res.url().includes('/api/v1/github/sync')) {
      unexpected500s.push(`${res.status()} ${res.request().method()} ${res.url()}`);
    }
  });

  const ts = Date.now();
  const email = `e2e_hardening_${ts}@college.edu`;
  const password = 'StrongPassword123!';
  const report = [];

  try {
    // 1. Public & Auth Routes + Responsive Checks
    for (const pubRoute of ['/', '/login', '/register', '/forgot-password', '/reset-password', '/verify-email']) {
      const resp = await page.goto(`${FRONTEND}${pubRoute}`, { waitUntil: 'networkidle' });
      assert.equal(resp.status(), 200, `Expected 200 on ${pubRoute}`);
      await checkResponsiveNoOverflow(page, pubRoute, report);
    }

    // Verify landing primary button uses Indigo (#4338CA -> rgb(67, 56, 202))
    await page.goto(`${FRONTEND}/`, { waitUntil: 'networkidle' });
    const primaryRgb = await page.evaluate(() => {
      const el = document.querySelector('a[href="/register"]');
      return el ? getComputedStyle(el).backgroundColor : '';
    });
    assert.equal(primaryRgb, 'rgb(67, 56, 202)', `Expected Indigo primary rgb(67, 56, 202), got ${primaryRgb}`);
    report.push('Indigo design tokens verified: PASS');

    // 2. Register & Login
    await page.goto(`${FRONTEND}/register`, { waitUntil: 'networkidle' });
    await page.fill('input[name="firstName"]', 'Meera');
    await page.fill('input[name="lastName"]', 'Nair');
    await page.fill('input[name="email"]', email);
    await page.fill('input[name="password"]', password);
    await page.fill('input[name="passwordConfirm"]', password);
    await Promise.all([page.waitForURL('**/login**'), page.click('button[type="submit"]')]);

    await page.fill('input[name="email"]', email);
    await page.fill('input[name="password"]', password);
    await Promise.all([page.waitForURL('**/dashboard**'), page.click('button[type="submit"]')]);
    await page.waitForLoadState('networkidle');
    report.push('Auth Register + Session Login: PASS');

    // 3. Onboarding Flow: Steps 1..5 -> Persistence -> Complete
    await page.goto(`${FRONTEND}/onboarding`, { waitUntil: 'networkidle' });
    const onbBody = await page.innerText('body');
    assert(!onbBody.includes('Arrives in Phase 5'), 'Found stale Phase 5 label on onboarding');
    assert(!onbBody.includes('Arrives in Phase 3'), 'Found stale Phase 3 label on onboarding');

    // Step 1: Personal info
    await page.fill('input[placeholder*="Ananya"]', 'Meera');
    await page.fill('input[placeholder*="Kerala"]', 'Kerala');
    await page.click('button:has-text("Save and Continue")');

    // Step 2: Education + ReferenceCollege empty-catalog fallback notice
    await page.waitForSelector('input[placeholder*="institution name"]');
    await page.fill('input[placeholder*="institution name"]', 'Model Engineering College');
    await page.fill('input[placeholder*="BTech"]', 'BTech');
    await page.click('button:has-text("Save and Continue")');

    // Step 3: Skills -> Python persisted into StudentSkill
    await page.waitForSelector('button:has-text("+ Python")');
    await page.click('button:has-text("+ Python")');
    const [step3Res] = await Promise.all([
      page.waitForResponse((r) => r.url().includes('/api/v1/profile/onboarding/step') && r.request().method() === 'POST' && r.status() !== 308),
      page.click('button:has-text("Save and Continue")'),
    ]);
    assert.equal(step3Res.status(), 200);

    // Step 4: Interests
    await page.fill('input[placeholder*="Backend Development"]', 'Backend Systems');
    await page.click('button:has-text("Save and Continue")');

    // Step 5: Target Role -> CareerGoal persisted
    await page.waitForSelector('#onb-target-role');
    await page.selectOption('#onb-target-role', 'Backend Developer');
    const [step5Res] = await Promise.all([
      page.waitForResponse((r) => r.url().includes('/api/v1/profile/onboarding/step') && r.request().method() === 'POST' && r.status() !== 308),
      page.click('button:has-text("Save and Continue")'),
    ]);
    assert.equal(step5Res.status(), 200);

    // Check Step 13 & Step 15 directly have no stale labels
    await page.click('button[role="tab"]:text-is("13")');
    assert(!(await page.innerText('body')).includes('Arrives in Phase'), 'Step 13 contains stale Phase note');
    await page.click('button[role="tab"]:text-is("15")');
    assert(!(await page.innerText('body')).includes('Arrives in Phase'), 'Step 15 contains stale Phase note');

    // Reload /onboarding to verify persistence across refresh, then Complete Onboarding
    await page.reload({ waitUntil: 'networkidle' });
    await Promise.all([
      page.waitForURL('**/dashboard**'),
      page.click('button:has-text("Complete Onboarding")'),
    ]);
    await checkResponsiveNoOverflow(page, '/onboarding', report);
    report.push('Onboarding Step 3/5 DB persistence & completion: PASS');

    // 4. Dashboard & Skills verify persisted StudentSkill & CareerGoal
    await page.goto(`${FRONTEND}/dashboard`, { waitUntil: 'networkidle' });
    const dashText = await page.innerText('body');
    assert(dashText.includes('Backend Developer'), 'Dashboard did not reflect persisted Backend Developer goal');
    await checkResponsiveNoOverflow(page, '/dashboard', report);

    await page.goto(`${FRONTEND}/skills`, { waitUntil: 'networkidle' });
    const skillsText = await page.innerText('body');
    assert(skillsText.includes('Python'), 'Onboarding Step 3 skill Python did not persist to /skills');
    await checkResponsiveNoOverflow(page, '/skills', report);

    // 5. Roadmap & Academics
    await page.goto(`${FRONTEND}/roadmap`, { waitUntil: 'networkidle' });
    await checkResponsiveNoOverflow(page, '/roadmap', report);

    await page.goto(`${FRONTEND}/academics`, { waitUntil: 'networkidle' });
    await page.click('button:has-text("Add Subject")');
    await page.fill('input[placeholder*="Operating Systems"]', 'Operating Systems');
    await page.click('button:has-text("Save Subject")');
    await page.waitForSelector('text=Operating Systems', { timeout: 10000 });
    await checkResponsiveNoOverflow(page, '/academics', report);

    // 6. Resume: Verify empty state (no Aarav Sharma / no 82/100) + Create + Persist + Edit + Delete
    await page.goto(`${FRONTEND}/resume`, { waitUntil: 'networkidle' });
    const resumeEmptyText = await page.innerText('body');
    assert(!resumeEmptyText.includes('Aarav Sharma'), 'Found fake Aarav Sharma default content on /resume');
    assert(resumeEmptyText.includes('No resume added yet'), 'Missing honest empty state on /resume');

    await page.click('button:has-text("Create Your Resume")');
    assert((await page.innerText('body')).includes('Not Measured Yet'), 'Expected Not Measured Yet before saving resume');
    await page.fill('#resume-title-input', 'Meera Backend Resume');
    await page.fill(
      '#resume-content-input',
      'Meera Nair | meera@college.edu | +91 9876543210\nEducation: B.Tech CS\nSkills: Python, Django, SQL\nProjects: Built REST API handling 300+ requests/s with 25% lower latency.'
    );
    const [saveRes] = await Promise.all([
      page.waitForResponse((r) => r.url().includes('/api/v1/resumes') && r.request().method() === 'POST' && r.status() !== 308),
      page.click('button:has-text("Analyze & Save")'),
    ]);
    assert.equal(saveRes.status(), 201);
    await page.waitForSelector('text=ATS Compatibility Score', { timeout: 10000 });
    await page.reload({ waitUntil: 'networkidle' });
    assert((await page.inputValue('#resume-title-input')) === 'Meera Backend Resume', 'Resume did not persist after reload');

    // Edit (PATCH) + Delete (204)
    await page.fill('#resume-title-input', 'Meera Backend Resume v2');
    const [patchRes] = await Promise.all([
      page.waitForResponse((r) => r.url().includes('/api/v1/resumes/') && r.request().method() === 'PATCH' && r.status() !== 308),
      page.click('button:has-text("Update & Re-Analyze")'),
    ]);
    assert.equal(patchRes.status(), 200);

    await page.click('button:has-text("Delete")');
    const [delRes] = await Promise.all([
      page.waitForResponse((r) => r.url().includes('/api/v1/resumes/') && r.request().method() === 'DELETE' && r.status() !== 308),
      page.click('button:has-text("Confirm Delete")'),
    ]);
    assert.equal(delRes.status(), 204);
    await checkResponsiveNoOverflow(page, '/resume', report);
    report.push('Resume Empty/Create/Patch/Delete & Zero Fake Default: PASS');

    // 7. Jobs: Verify honest empty state (no fake Razorpay/Swiggy/Zoho/Freshworks/Jio)
    await page.goto(`${FRONTEND}/jobs`, { waitUntil: 'networkidle' });
    const jobsText = await page.innerText('body');
    for (const fakeCo of ['Razorpay', 'Swiggy', 'Zoho', 'Freshworks', 'Jio Platforms']) {
      assert(!jobsText.includes(fakeCo), `Found fabricated company '${fakeCo}' on /jobs`);
    }
    assert(jobsText.includes('No verified jobs are currently available.'), 'Missing honest empty state on /jobs');
    await checkResponsiveNoOverflow(page, '/jobs', report);
    report.push('Jobs Honest Empty State: PASS');

    // 8. Interview, DSA (Honest Judge Unavailable), Deterministic Mentor
    await page.goto(`${FRONTEND}/interview`, { waitUntil: 'networkidle' });
    const intText = await page.innerText('body');
    assert(intText.toUpperCase().includes('DETERMINISTIC MODE'), 'Expected visible Deterministic Mode badge on /interview');
    assert(!intText.includes('38ms'), 'Found fake 38ms claim on /interview');

    await page.click('button:has-text("DSA Track")');
    await page.waitForSelector('text=Pair Target Sum', { timeout: 10000 });
    await page.click('text=Pair Target Sum');
    const [dsaRes] = await Promise.all([
      page.waitForResponse((r) => r.url().includes('/api/v1/dsa/submissions') && r.status() !== 308),
      page.click('button:has-text("Submit Solution")'),
    ]);
    assert([201, 503].includes(dsaRes.status()), `Expected 201 or 503 from DSA judge, got ${dsaRes.status()}`);
    if (dsaRes.status() === 503) {
      await page.waitForSelector('text=Judge Execution Unavailable', { timeout: 5000 });
    }
    await checkResponsiveNoOverflow(page, '/interview', report);
    report.push('Interview Deterministic Mode & Honest DSA Judge: PASS');

    // 9. GitHub: Verify POST sync sends CSRF (no 403 CSRF error) and fails honestly without fake repos
    await page.goto(`${FRONTEND}/github`, { waitUntil: 'networkidle' });
    await page.fill('#github-username-input', 'invalid user name!!');
    const [ghRes] = await Promise.all([
      page.waitForResponse((r) => r.url().includes('/api/v1/github/sync') && r.status() !== 308),
      page.click('button:has-text("Connect GitHub")'),
    ]);
    assert.equal(ghRes.status(), 400, `Expected 400 VALIDATION_ERROR (not 403 CSRF) on invalid GitHub username, got ${ghRes.status()}`);
    await page.waitForSelector('[role="alert"]', { timeout: 5000 });
    await checkResponsiveNoOverflow(page, '/github', report);
    report.push('GitHub CSRF + No Fake Repo Fallback: PASS');

    // 10. Analytics: Verify Log Study Session works via session+CSRF (no 403)
    await page.goto(`${FRONTEND}/analytics`, { waitUntil: 'networkidle' });
    await page.click('button:has-text("Log Study Session")');
    await page.fill('#log-minutes', '45');
    const [logRes] = await Promise.all([
      page.waitForResponse((r) => r.url().includes('/api/v1/analytics/log-activity') && r.request().method() === 'POST' && r.status() !== 308),
      page.click('button:has-text("Record Activity")'),
    ]);
    assert.equal(logRes.status(), 200, `Expected 200 on POST /analytics/log-activity/, got ${logRes.status()}`);
    await page.waitForSelector('text=45', { timeout: 5000 });
    await checkResponsiveNoOverflow(page, '/analytics', report);
    report.push('Analytics Log Study Session (CSRF 200): PASS');

    // 11. College & Server-Side Security Verification from authenticated Student browser context
    await page.goto(`${FRONTEND}/college`, { waitUntil: 'networkidle' });
    const collegeText = await page.innerText('body');
    assert(!collegeText.includes('Platform Admin'), 'Student UI should not expose Platform Admin tab');

    // Prove directly inside authenticated browser that Student CANNOT POST /college/drives/ or GET /admin/metrics/ (403)
    allowIntentional403 = true;
    const secCheck = await page.evaluate(async () => {
      const csrfRes = await fetch('/api/v1/auth/csrf/', { credentials: 'same-origin' });
      const csrfJson = await csrfRes.json();
      const csrfToken = csrfJson.data.csrfToken;

      const postDrive = await fetch('/api/v1/college/drives/', {
        method: 'POST',
        credentials: 'same-origin',
        headers: { 'Content-Type': 'application/json', 'X-CSRFToken': csrfToken },
        body: JSON.stringify({ company_name: 'Bypass', role_title: 'Bypass', drive_date: '2026-12-30' }),
      });
      const getAdmin = await fetch('/api/v1/admin/metrics/', { credentials: 'same-origin' });
      return { driveStatus: postDrive.status, adminStatus: getAdmin.status };
    });
    allowIntentional403 = false;
    assert.equal(secCheck.driveStatus, 403, `Student POST /college/drives/ must return 403, got ${secCheck.driveStatus}`);
    assert.equal(secCheck.adminStatus, 403, `Student GET /admin/metrics/ must return 403, got ${secCheck.adminStatus}`);
    await checkResponsiveNoOverflow(page, '/college', report);
    report.push('College TPO/Admin 403 Server Enforcement & Contracts: PASS');

    // 12. Profile & Settings
    await page.goto(`${FRONTEND}/profile`, { waitUntil: 'networkidle' });
    await checkResponsiveNoOverflow(page, '/profile', report);

    await page.goto(`${FRONTEND}/settings`, { waitUntil: 'networkidle' });
    const settingsText = await page.innerText('body');
    assert(settingsText.toLowerCase().includes('student'), 'Expected read-only student role on /settings');
    await checkResponsiveNoOverflow(page, '/settings', report);

    assert.equal(pageErrors.length, 0, `Uncaught page errors: ${pageErrors.join(' | ')}`);
    assert.equal(consoleErrors.length, 0, `Console errors: ${consoleErrors.join(' | ')}`);
    assert.equal(unexpected500s.length, 0, `Unexpected 5xx responses: ${unexpected500s.join(' | ')}`);

    console.log(JSON.stringify({ status: 'PASS', checksRun: report.length, checks: report }, null, 2));
  } catch (err) {
    console.error('E2E HARDENING SUITE FAILED:', err);
    process.exitCode = 1;
  } finally {
    await browser.close();
  }
}

main();
