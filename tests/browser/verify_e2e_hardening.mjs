import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { createRequire } from 'node:module';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const PROJECT_ROOT = path.resolve(__dirname, '../..');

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

  // Fulfill external GitHub CDN avatar requests cleanly when tests run inside an offline sandbox
  await page.route('https://avatars.githubusercontent.com/**', (route) =>
    route.fulfill({
      status: 200,
      contentType: 'image/svg+xml',
      body: '<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64"/>',
    })
  );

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
    for (const pubRoute of ['/', '/login', '/register', '/forgot-password', '/reset-password', '/verify-email', '/privacy', '/terms']) {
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

    // Verify GO StudentOS logos and app icons serve 200 & render cleanly across light/dark modes
    for (const assetPath of [
      '/logos/logo-mark.png',
      '/logos/logo-app-icon.png',
      '/logos/logo-wordmark-light.png',
      '/logos/logo-wordmark-dark.png',
      '/icon.png',
      '/apple-icon.png',
      '/favicon.ico',
    ]) {
      const assetRes = await page.request.get(`${FRONTEND}${assetPath}`);
      assert.equal(assetRes.status(), 200, `Expected HTTP 200 for logo asset ${assetPath}`);
    }
    const landingLogoLoaded = await page.evaluate(() => {
      const imgs = Array.from(document.querySelectorAll('img[alt="GO StudentOS"]'));
      return imgs.length >= 2 && imgs.every((img) => img.complete && img.naturalWidth > 0);
    });
    assert(landingLogoLoaded, 'Expected light and dark GO StudentOS logos to finish loading cleanly on /');
    report.push('Indigo design tokens & GO StudentOS logo assets verified: PASS');

    // 2. Register (weak password field error + valid signup), Email Verification Enforcement, Resend Button & Verified Login
    await page.goto(`${FRONTEND}/register`, { waitUntil: 'networkidle' });
    await page.fill('input[name="firstName"]', 'Meera');
    await page.fill('input[name="lastName"]', 'Nair');
    await page.fill('input[name="email"]', email);
    await page.fill('input[name="password"]', '12345678');
    await page.fill('input[name="passwordConfirm"]', '12345678');
    await Promise.all([
      page.waitForResponse((r) => r.url().includes('/api/v1/auth/register') && r.request().method() === 'POST' && r.status() !== 308),
      page.click('button[type="submit"]'),
    ]);
    await page.waitForSelector('#password-error');
    const weakPwMsg = await page.innerText('#password-error');
    assert(weakPwMsg.toLowerCase().includes('password'), `Expected visible weak password field error, got: ${weakPwMsg}`);

    await page.fill('input[name="password"]', password);
    await page.fill('input[name="passwordConfirm"]', password);
    await Promise.all([
      page.waitForResponse((r) => r.url().includes('/api/v1/auth/register') && r.request().method() === 'POST' && r.status() !== 308),
      page.click('button[type="submit"]'),
    ]);
    await page.waitForSelector('text=Verify your email before signing in');
    const regConfirmText = await page.innerText('body');
    assert(regConfirmText.includes(email), `Registration confirmation missing target email ${email}`);
    assert(
      regConfirmText.toLowerCase().includes('verify your email'),
      'Registration confirmation must state email must be verified before signing in'
    );

    // Navigate to login and verify unverified login fails with expected message & resend button
    await Promise.all([page.waitForURL('**/login**'), page.click('a[href="/login"]')]);
    await page.fill('input[name="email"]', email);
    await page.fill('input[name="password"]', password);
    await Promise.all([
      page.waitForResponse((r) => r.url().includes('/api/v1/auth/login') && r.request().method() === 'POST' && r.status() !== 308),
      page.click('button[type="submit"]'),
    ]);
    await page.waitForSelector('text=Please verify your email before signing in.');
    const [resendRes] = await Promise.all([
      page.waitForResponse((r) => r.url().includes('/api/v1/auth/resend-verification') && r.request().method() === 'POST' && r.status() !== 308),
      page.click('button:has-text("Resend verification email")'),
    ]);
    assert.equal(resendRes.status(), 200, `Expected 200 from resend verification, got ${resendRes.status()}`);
    await page.waitForSelector('[role="status"]');

    // Mint verification token via test harness and verify via real /verify-email UI
    const verifyTok = execFileSync(
      'python',
      [
        '-c',
        'import os, sys; sys.path.insert(0, "backend"); os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.dev"); import django; django.setup(); from apps.accounts.models import User; from apps.accounts.services import create_email_verification_token; u = User.objects.get(email=os.environ["VERIFY_TARGET_EMAIL"]); print(create_email_verification_token(u))',
      ],
      {
        cwd: PROJECT_ROOT,
        encoding: 'utf-8',
        env: { ...process.env, VERIFY_TARGET_EMAIL: email, DJANGO_COLORS: 'nocolor' },
      }
    ).trim().split(/\r?\n/).pop();

    await page.goto(`${FRONTEND}/verify-email?token=${encodeURIComponent(verifyTok)}`, { waitUntil: 'networkidle' });
    await Promise.all([
      page.waitForResponse((r) => r.url().includes('/api/v1/auth/verify-email') && r.request().method() === 'POST' && r.status() !== 308),
      page.click('button:has-text("Verify Email")'),
    ]);
    await page.waitForSelector('text=Your email address has been verified successfully.');
    await Promise.all([page.waitForURL('**/login**'), page.click('a[href="/login"]')]);

    await page.fill('input[name="email"]', email);
    await page.fill('input[name="password"]', password);
    await Promise.all([page.waitForURL('**/dashboard**'), page.click('button[type="submit"]')]);
    await page.waitForLoadState('networkidle');
    report.push('Auth Register + Email Verification + Resend + Session Login: PASS');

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
    await page.waitForSelector('text=Written Study Notes:', { timeout: 10000 });
    const roadmapText = await page.innerText('body');
    const roadmapLower = roadmapText.toLowerCase();
    assert(!roadmapLower.includes('to finish'), 'Roadmap should not show expected finish time estimates');
    assert(!roadmapLower.includes('remaining hrs'), 'Roadmap should not show remaining hours estimate');
    assert(!roadmapLower.includes('total workload'), 'Roadmap should not show workload time card');
    assert(!roadmapLower.includes('target timeline'), 'Roadmap should not show timeline estimate card');
    assert(!roadmapLower.includes('guided study steps'), 'Roadmap should not show Guided Study Steps');
    assert(roadmapLower.includes('syllabus notes progression'), 'Roadmap missing structured Syllabus Notes Progression');
    assert(roadmapLower.includes('key study notes'), 'Roadmap missing Key Study Notes');
    assert(roadmapLower.includes('practice project'), 'Roadmap missing Practice Project');
    assert(!roadmapLower.includes('youtube'), 'Roadmap should use study notes, not video links');

    // Toggle Written Study Notes stage completion + Milestone Mark Completed / Reopen + Q&A self-check
    const markStageBtn = page.locator('button[role="checkbox"]:has-text("Mark Done")').first();
    await markStageBtn.waitFor({ timeout: 5000 });
    await Promise.all([
      page.waitForResponse((r) => r.url().includes('/api/v1/roadmap/tasks/') && r.request().method() === 'POST' && r.status() !== 308),
      markStageBtn.click(),
    ]);
    await page.waitForSelector('text=1/4 sections', { timeout: 10000 });

    const markCompletedBtn = page.locator('button:has-text("Mark Completed")').first();
    await Promise.all([
      page.waitForResponse((r) => r.url().includes('/api/v1/roadmap/milestones/') && r.request().method() === 'POST' && r.status() !== 308),
      markCompletedBtn.click(),
    ]);
    await page.waitForSelector('text=4/4 sections (100%)', { timeout: 10000 });
    await page.waitForSelector('button:has-text("Reopen")', { timeout: 5000 });

    const showAnsBtn = page.locator('button:has-text("Show answer")').first();
    if (await showAnsBtn.count()) {
      await showAnsBtn.click();
      await page.waitForSelector('button:has-text("Hide answer")', { timeout: 5000 });
    }
    await page.click('button:has-text("Browse All 61 Skill Notes")');
    await page.waitForSelector('#notes-library-search', { timeout: 10000 });
    await page.fill('#notes-library-search', 'Docker');
    await page.locator('section[aria-labelledby="study-notes-library-heading"] button:has-text("Docker")').first().click();
    await page.waitForSelector('text=Containerise an app and its database.', { timeout: 10000 });
    await checkResponsiveNoOverflow(page, '/roadmap', report);
    report.push('Roadmap written study notes progress + milestone completion + 61-skill library: PASS');

    // Verify Career Roadmap progress synced directly into /skills (Skills & Gaps) + Verify Quiz modal
    await page.goto(`${FRONTEND}/skills`, { waitUntil: 'networkidle' });
    await page.waitForSelector('text=Career Roadmap Sync:', { timeout: 10000 });
    const verifyQuizBtn = page.locator('button:has-text("Verify Quiz")').first();
    await verifyQuizBtn.waitFor({ timeout: 5000 });
    await Promise.all([
      page.waitForResponse((r) => r.url().includes('/api/v1/skills/quiz/') && r.status() !== 308),
      verifyQuizBtn.click(),
    ]);
    await page.waitForSelector('#skill-quiz-title', { timeout: 5000 });
    await page.keyboard.press('Escape');
    await page.waitForSelector('#skill-quiz-title', { state: 'detached' });

    await page.click('button:has-text("Skill Gaps Matrix")');
    await page.waitForSelector('text=Roadmap Progress', { timeout: 5000 });
    await page.waitForSelector('text=Completed (4/4)', { timeout: 10000 });
    await checkResponsiveNoOverflow(page, '/skills', report);
    report.push('Skills & Gaps synced with Career Roadmap completion + Skill Quiz modal: PASS');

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

    // 7. Verified Jobs module removed: verify nav does not expose /jobs and routes return 404
    const hasJobsNav = await page.evaluate(() => Boolean(document.querySelector('a[href="/jobs"]')));
    assert(!hasJobsNav, 'Sidebar navigation must not contain removed /jobs link');
    const jobsPageRes = await page.goto(`${FRONTEND}/jobs`, { waitUntil: 'networkidle' });
    assert.equal(jobsPageRes.status(), 404, `Expected 404 on removed /jobs route, got ${jobsPageRes.status()}`);
    const jobsApiStatus = await page.evaluate(async () => {
      const r = await fetch('/api/v1/jobs/', { credentials: 'same-origin' });
      return r.status;
    });
    assert.equal(jobsApiStatus, 404, `Expected 404 on removed /api/v1/jobs/ endpoint, got ${jobsApiStatus}`);
    report.push('Verified Jobs Module Removed (Nav absent & /jobs 404): PASS');

    // 8. Interview (Input Analysis + No Predefined Praise), DSA (Honest Judge Unavailable), Mentor
    await page.goto(`${FRONTEND}/interview`, { waitUntil: 'networkidle' });
    const intText = await page.innerText('body');
    assert(intText.toUpperCase().includes('DETERMINISTIC MODE'), 'Expected visible Deterministic Mode badge on /interview');
    assert(!intText.includes('38ms'), 'Found fake 38ms claim on /interview');

    // Start a Mock Interview session and verify input analysis rejects canned praise on "I don't know"
    await page.click('button:has-text("Start Session")');
    await page.waitForSelector('#interview-answer-input', { timeout: 10000 });
    await page.fill('#interview-answer-input', "I don't know");
    await Promise.all([
      page.waitForResponse((r) => r.url().includes('/messages') && r.request().method() === 'POST' && r.status() !== 308),
      page.click('button:has-text("Send")'),
    ]);
    await page.waitForSelector('text=Needs Concrete Detail', { timeout: 10000 });
    const afterWeak = await page.innerText('body');
    assert(!afterWeak.includes('Great explanation'), 'Simulator should NOT return predefined Great explanation on weak input');

    // Send a substantive answer and verify detected concepts appear
    await page.fill(
      '#interview-answer-input',
      'I would use Redis caching with a 60s TTL to reduce SQL read latency compared to querying PostgreSQL on every API request, and invalidate cache keys on writes.'
    );
    await Promise.all([
      page.waitForResponse((r) => r.url().includes('/messages') && r.request().method() === 'POST' && r.status() !== 308),
      page.click('button:has-text("Send")'),
    ]);
    await page.waitForSelector('text=Strong Depth', { timeout: 10000 });

    // Switch to Mentor (Analyzer), send a skill query, and verify persisted analysis response
    await page.click('button:has-text("Mentor (Analyzer)")');
    await page.waitForSelector('#mentor-query-input', { timeout: 5000 });
    await page.fill('#mentor-query-input', 'How should I learn Docker for my backend role?');
    await Promise.all([
      page.waitForResponse((r) => r.url().includes('/api/v1/mentor/chat') && r.request().method() === 'POST' && r.status() !== 308),
      page.click('button:has-text("Ask Mentor")'),
    ]);
    await page.waitForSelector('text=Docker Analysis:', { timeout: 10000 });

    await page.click('button:has-text("DSA Track")');
    await page.waitForSelector('text=Pair Target Sum', { timeout: 10000 });
    await page.click('text=Pair Target Sum');
    await page.waitForSelector('#dsa-language-select', { timeout: 5000 });
    const langOptions = await page.locator('#dsa-language-select option').allTextContents();
    assert(langOptions.length >= 4, `Expected multi-language options in DSA judge selector, got ${langOptions}`);
    const [dsaRes] = await Promise.all([
      page.waitForResponse((r) => r.url().includes('/api/v1/dsa/submissions') && r.status() !== 308),
      page.click('button:has-text("Submit Solution")'),
    ]);
    assert([201, 503].includes(dsaRes.status()), `Expected 201 or 503 from DSA judge, got ${dsaRes.status()}`);
    if (dsaRes.status() === 503) {
      await page.waitForSelector('text=Judge Execution Unavailable', { timeout: 5000 });
    }
    await checkResponsiveNoOverflow(page, '/interview', report);
    report.push('Interview Input Analysis + Analyzer Mentor + Honest DSA Judge: PASS');

    // 9. GitHub: Verify POST sync sends CSRF (no 403 CSRF error) and fails honestly without fake repos
    await page.goto(`${FRONTEND}/github`, { waitUntil: 'networkidle' });
    await page.fill('#github-username-input', 'invalid user name!!');
    const [ghRes] = await Promise.all([
      page.waitForResponse((r) => r.url().includes('/api/v1/github/sync') && r.status() !== 308),
      page.click('button:has-text("Connect GitHub")'),
    ]);
    assert.equal(ghRes.status(), 400, `Expected 400 VALIDATION_ERROR (not 403 CSRF) on invalid GitHub username, got ${ghRes.status()}`);
    await page.waitForSelector('[role="alert"]', { timeout: 5000 });

    // Sync explicit repository payload via API client in session and verify Remove Account button appears & clears it
    const syncRes = await page.evaluate(async () => {
      const csrf = (await (await fetch('/api/v1/auth/csrf/', { credentials: 'same-origin' })).json()).data.csrfToken;
      const r = await fetch('/api/v1/github/sync/', {
        method: 'POST',
        credentials: 'same-origin',
        headers: { 'Content-Type': 'application/json', 'X-CSRFToken': csrf },
        body: JSON.stringify({
          username: 'octocat',
          repositories: [
            {
              name: 'portfolio-api',
              full_name: 'octocat/portfolio-api',
              html_url: 'https://github.com/octocat/portfolio-api',
              description: 'Backend API built with Django and PostgreSQL',
              language: 'Python',
              stars_count: 5,
              forks_count: 1,
              has_readme: true,
              has_tests: true,
              commit_count: 12,
              topics: ['python', 'django'],
            },
          ],
        }),
      });
      return r.status;
    });
    assert.equal(syncRes, 200, `Expected 200 on explicit GitHub sync, got ${syncRes}`);
    await page.reload({ waitUntil: 'networkidle' });
    await page.waitForSelector('button:has-text("Remove Account")');
    const [rmRes] = await Promise.all([
      page.waitForResponse((r) => r.url().includes('/api/v1/github/profile') && r.status() !== 308 && r.request().method() === 'DELETE'),
      page.click('button:has-text("Remove Account")'),
    ]);
    assert.equal(rmRes.status(), 200, `Expected 200 on DELETE /api/v1/github/profile/, got ${rmRes.status()}`);
    await page.waitForSelector('text=No GitHub Portfolio Connected');

    await checkResponsiveNoOverflow(page, '/github', report);
    report.push('GitHub CSRF + No Fake Repo Fallback + Remove Account Button: PASS');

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
      const provTpo = await fetch('/api/v1/admin/tpo/provision/', {
        method: 'POST',
        credentials: 'same-origin',
        headers: { 'Content-Type': 'application/json', 'X-CSRFToken': csrfToken },
        body: JSON.stringify({ email: 'fake@example.com', college_id: 1 }),
      });
      return { driveStatus: postDrive.status, adminStatus: getAdmin.status, tpoProvisionStatus: provTpo.status };
    });
    allowIntentional403 = false;
    assert.equal(secCheck.driveStatus, 403, `Student POST /college/drives/ must return 403, got ${secCheck.driveStatus}`);
    assert.equal(secCheck.adminStatus, 403, `Student GET /admin/metrics/ must return 403, got ${secCheck.adminStatus}`);
    assert.equal(secCheck.tpoProvisionStatus, 403, `Student POST /admin/tpo/provision/ must return 403, got ${secCheck.tpoProvisionStatus}`);
    await checkResponsiveNoOverflow(page, '/college', report);
    report.push('College TPO/Admin 403 Server Enforcement & Contracts: PASS');

    // 12. Profile & Settings
    await page.goto(`${FRONTEND}/profile`, { waitUntil: 'networkidle' });
    await checkResponsiveNoOverflow(page, '/profile', report);

    await page.goto(`${FRONTEND}/settings`, { waitUntil: 'networkidle' });
    const settingsText = await page.innerText('body');
    assert(settingsText.toLowerCase().includes('student'), 'Expected read-only student role on /settings');
    assert(settingsText.includes('Connected Accounts & Privacy'), 'Expected Connected Accounts & Privacy section on /settings');

    // Open GitHub OAuth DPDP Privacy Notice dialog, verify notice & Escape close
    const [noticeRes] = await Promise.all([
      page.waitForResponse((r) => r.url().includes('/api/connect/github/start') && r.status() !== 308 && r.request().method() === 'GET'),
      page.click('button:has-text("Connect GitHub...")'),
    ]);
    assert.equal(noticeRes.status(), 200, `Expected 200 on GET /api/connect/github/start/, got ${noticeRes.status()}`);
    const noticeJson = await noticeRes.json();
    await page.waitForSelector('#oauth-consent-title');
    const modalText = await page.innerText('[role="dialog"]');
    assert(modalText.includes('Data Protection Board of India'), 'Expected DPDP notice choices in dialog');
    assert(modalText.includes('aged 18 or over'), 'Expected age 18+ confirmation checkbox in dialog');

    if (noticeJson?.data?.configured) {
      const checkboxes = page.locator('[role="dialog"] input[type="checkbox"]');
      await checkboxes.nth(0).check();
      await checkboxes.nth(1).check();
      const continueDisabled = await page.locator('[role="dialog"] button:has-text("Continue to GitHub")').isDisabled();
      assert.equal(continueDisabled, false, 'Expected Continue to GitHub button enabled after ticking both checkboxes');
      const oauthStartCheck = await page.evaluate(async (version) => {
        const csrfRes = await fetch('/api/v1/auth/csrf/', { credentials: 'same-origin' });
        const csrf = (await csrfRes.json()).data.csrfToken;
        const r = await fetch('/api/connect/github/start/', {
          method: 'POST',
          credentials: 'same-origin',
          headers: { 'Content-Type': 'application/json', 'X-CSRFToken': csrf },
          body: JSON.stringify({ agreed: true, is_adult: true, version }),
        });
        return { status: r.status, body: await r.json() };
      }, noticeJson.data.version);
      assert.equal(oauthStartCheck.status, 200, `Expected 200 on POST /api/connect/github/start/, got ${oauthStartCheck.status}`);
      assert(
        oauthStartCheck.body?.data?.url?.startsWith('https://github.com/login/oauth/authorize?'),
        `Expected real GitHub OAuth authorize URL, got ${oauthStartCheck.body?.data?.url}`
      );
    }

    await page.keyboard.press('Escape');
    await page.waitForSelector('#oauth-consent-title', { state: 'detached' });

    // Open LinkedIn OAuth DPDP Privacy Notice dialog & close on Escape
    const [liNoticeRes] = await Promise.all([
      page.waitForResponse((r) => r.url().includes('/api/connect/linkedin/start') && r.status() !== 308 && r.request().method() === 'GET'),
      page.click('button:has-text("Connect LinkedIn...")'),
    ]);
    assert.equal(liNoticeRes.status(), 200, `Expected 200 on GET /api/connect/linkedin/start/, got ${liNoticeRes.status()}`);
    await page.waitForSelector('#oauth-consent-title');
    await page.keyboard.press('Escape');
    await page.waitForSelector('#oauth-consent-title', { state: 'detached' });

    // Test Settings DPDP JSON Data Export
    const [exportRes] = await Promise.all([
      page.waitForResponse((r) => r.url().includes('/api/v1/auth/export') && r.status() !== 308),
      page.click('button:has-text("Download My Data (JSON)")'),
    ]);
    assert.equal(exportRes.status(), 200, `Expected 200 on GET /api/v1/auth/export/, got ${exportRes.status()}`);
    await page.waitForSelector('text=Downloaded your GO StudentOS JSON data export.', { timeout: 5000 });

    await checkResponsiveNoOverflow(page, '/settings', report);
    report.push('Settings GitHub & LinkedIn OAuth Privacy Notices + JSON Data Export: PASS');

    // 13. OAuth Callback Route (/connect/github) honest state validation & responsiveness
    const [cbRes] = await Promise.all([
      page.waitForResponse((r) => r.url().includes('/api/connect/github') && !r.url().includes('/start') && r.status() !== 308 && r.request().method() === 'POST'),
      page.goto(`${FRONTEND}/connect/github?code=sample&state=invalid-state`, { waitUntil: 'networkidle' }),
    ]);
    assert.equal(cbRes.status(), 400, `Expected 400 on invalid OAuth state (not 403 CSRF or 500), got ${cbRes.status()}`);
    await page.waitForSelector('[role="alert"]');
    await checkResponsiveNoOverflow(page, '/connect/github', report);
    report.push('OAuth Callback Route (/connect/github) CSRF & Error Handling: PASS');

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
