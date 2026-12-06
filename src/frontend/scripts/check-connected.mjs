import assert from 'node:assert/strict';
import { chromium } from 'playwright';

const baseUrl = process.env.SOC_TEST_FRONTEND ?? 'http://127.0.0.1:5173';
const browser = await chromium.launch({
  executablePath: process.env.SOC_TEST_CHROME || undefined,
});
async function openConnectedSession(page, condition) {
  await page.getByLabel('Evidence source').selectOption('connected');
  await page.getByLabel('Condition').selectOption(condition);
  await page.getByRole('button', { name: 'Open connected session' }).click();
}

try {
  const context = await browser.newContext({ viewport: { width: 1280, height: 650 } });
  const first = await context.newPage();
  await first.addInitScript(() => {
    const fetchNormally = window.fetch.bind(window);
    window.fetch = (url, options) => {
      if (window.stallDraftSave && String(url).endsWith('/draft')) {
        return new Promise((_, reject) => {
          options.signal.addEventListener('abort', () => reject(options.signal.reason), {
            once: true,
          });
        });
      }
      return fetchNormally(url, options);
    };
  });
  const openedSession = first.waitForResponse(
    (response) => response.url().endsWith('/sessions') && response.request().method() === 'POST',
  );
  await first.goto(baseUrl);
  await openConnectedSession(first, 'A');
  await first.getByText('350 records', { exact: true }).waitFor();
  const created = await (await openedSession).json();
  const humanSession = new URL(first.url()).searchParams.get('session');
  assert.ok(humanSession);
  await first.goto(baseUrl);
  await first.getByRole('link', { name: 'Resume investigation' }).waitFor();
  assert.equal(await first.getByRole('link', { name: 'AI only', exact: true }).count(), 0);
  await first.goto(baseUrl + '/?case=case_01&mode=C');
  await first.getByText('350 records', { exact: true }).waitFor();
  assert.equal(new URL(first.url()).searchParams.get('session'), humanSession);
  assert.equal(await first.getByRole('region', { name: 'AI advice' }).count(), 0);

  const records = first.getByRole('region', { name: 'Evidence records' });
  const layout = await records.evaluate((list) => {
    list.scrollTop = list.scrollHeight;
    const inspector = document.getElementById('record-inspector').getBoundingClientRect();
    const panel = document.querySelector('.evidence-panel').getBoundingClientRect();
    return {
      scrolls: list.scrollTop > 0,
      inspectorAccessible: inspector.top < panel.bottom && inspector.bottom <= panel.bottom + 1,
    };
  });
  assert.deepEqual(layout, { scrolls: true, inspectorAccessible: true });
  await first.getByRole('button', { name: 'Next', exact: true }).click();
  await first.getByText('Page 2 of 7', { exact: true }).waitFor();

  const search = first.getByRole('searchbox', { name: 'Search evidence' });
  await search.fill('NO-MATCH-SCRUM-91');
  await first.getByText('No records match your filters.', { exact: true }).waitFor();
  await first.getByRole('combobox', { name: 'Record type' }).selectOption('Email');
  await first.getByRole('button', { name: 'Clear filters' }).click();
  await first.getByText('Page 1 of 7', { exact: true }).waitFor();
  await search.fill('EVENT-39');
  const recorded = first.waitForResponse(
    (response) => response.url().endsWith('/events') && response.request().method() === 'POST',
  );
  await first.getByRole('button', { name: /^EVENT-39 Windows Event/ }).click();
  const response = await recorded;
  assert.equal(response.status(), 200);
  const event = response.request().postDataJSON();
  assert.deepEqual(await response.json(), event);
  assert.equal(event.event_type, 'evidence_view');
  assert.equal(event.session_id, created.id);
  assert.deepEqual(event.metadata, { evidence_id: 'EVENT-39' });
  assert.ok(Number.isInteger(event.elapsed_ms) && event.elapsed_ms >= 0);
  assert.match(event.occurred_at_utc, /Z$/);
  await first
    .getByRole('button', { name: 'Cite EVENT-39 as supporting evidence', exact: true })
    .click();
  const original = first.getByRole('region', { name: 'Original record' });
  await original.getByRole('heading', { name: 'Windows Event 7' }).waitFor();
  assert.match(
    await original.getByRole('region', { name: 'Raw text for EVENT-39' }).textContent(),
    /\b7\b/,
  );
  await first.route('**/events', (route) => route.abort());
  await first.getByRole('button', { name: /^EVENT-39 Windows Event/ }).click();
  await first
    .getByRole('alert')
    .filter({ hasText: 'investigation actions could not be confirmed' })
    .waitFor();
  await original.getByRole('region', { name: 'Raw text for EVENT-39' }).waitFor();
  await first.unroute('**/events');
  const reasoning = first.getByRole('textbox', { name: 'Your reasoning' });
  await reasoning.fill('Initial Case 1 draft');
  await first.getByRole('button', { name: 'Save draft' }).click();
  await first.getByText('Saved on server', { exact: true }).waitFor();

  // Stall a draft request until the client's abort signal fires.
  await first.evaluate(() => {
    window.stallDraftSave = true;
  });
  await reasoning.fill('Keep this text after a failed save');
  await first.getByRole('button', { name: 'Save draft' }).click();
  await first.getByRole('alert').filter({ hasText: 'session request timed out' }).waitFor();
  assert.equal(await reasoning.inputValue(), 'Keep this text after a failed save');
  await first.evaluate(() => {
    window.stallDraftSave = false;
  });

  const attempt = await first.evaluate(() => Object.entries(sessionStorage));
  const second = await context.newPage();
  await second.addInitScript((entries) => {
    for (const [key, value] of entries) sessionStorage.setItem(key, value);
  }, attempt);
  await second.goto(first.url());
  const otherReasoning = second.getByRole('textbox', { name: 'Your reasoning' });
  assert.equal(await otherReasoning.inputValue(), 'Initial Case 1 draft');
  await otherReasoning.fill('Submitted from the other tab');
  await second.getByRole('button', { name: 'Finalise findings' }).click();
  await second.getByRole('button', { name: 'Confirm finalisation' }).click();
  await second.getByText('Finalised on server', { exact: true }).waitFor();

  await first.getByRole('button', { name: 'Save draft' }).click();
  await first
    .getByRole('alert')
    .filter({ hasText: 'The session has changed on the server' })
    .waitFor();
  assert.equal(await reasoning.inputValue(), 'Keep this text after a failed save');
  assert.equal(await reasoning.isEnabled(), true);

  await second.reload();
  await second.getByText('Finalised on server', { exact: true }).waitFor();
  assert.equal(await otherReasoning.inputValue(), 'Submitted from the other tab');
  assert.equal(await otherReasoning.isEnabled(), false);

  await first.getByRole('button', { name: 'Case brief' }).click();
  await first
    .getByRole('dialog')
    .getByText(/saved to the session API in SQLite/)
    .waitFor();
  const retry = await context.newPage();
  let unavailable = true;
  let release;
  const blocked = new Promise((resolve) => {
    release = resolve;
  });
  await retry.route('**/sessions/case-01', async (route) => {
    if (!unavailable) return route.continue();
    await blocked;
    return route.abort();
  });
  await retry.goto(baseUrl + '/?case=case_01&mode=A');
  await retry.getByRole('heading', { name: 'Opening the workspace' }).waitFor();
  release();
  await retry.getByRole('heading', { name: 'Case unavailable' }).waitFor();
  unavailable = false;
  await retry.getByRole('button', { name: 'Try again' }).click();
  await retry.getByText('350 records', { exact: true }).waitFor();
  const combined = await context.newPage();
  await combined.goto(baseUrl);
  await combined.route('**/sessions/*/advice', (route) => route.abort());
  await openConnectedSession(combined, 'C');
  await combined.getByRole('heading', { name: 'Case unavailable' }).waitFor();
  await combined.unroute('**/sessions/*/advice');
  await combined.getByRole('button', { name: 'Try again' }).click();

  const advice = combined.getByRole('region', { name: 'AI advice' });
  await advice.getByText(/Fixed-rule advice/).waitFor();
  const claims = advice.getByRole('article');
  assert.equal(await claims.count(), 2);
  for (const claim of await claims.all()) {
    for (const source of await claim
      .getByRole('button', { name: /^Inspect source EVENT-/ })
      .all()) {
      const id = (await source.getAttribute('aria-label')).replace('Inspect source ', '');
      await source.click();
      await combined.getByRole('region', { name: 'Raw text for ' + id, exact: true }).waitFor();
    }
  }
  const registry = advice.getByRole('article', { name: 'Review the registry references' });
  const reviewResponses = [];
  combined.on('response', (response) => {
    if (response.url().endsWith('/decisions') && response.request().method() === 'POST') {
      reviewResponses.push(response);
    }
  });
  await registry.getByRole('button', { name: 'Reject', exact: true }).click();
  assert.equal(await registry.getByRole('button', { name: 'Add to findings' }).count(), 0);
  await registry.getByRole('button', { name: 'Accept', exact: true }).click();
  assert.equal(await combined.getByRole('textbox', { name: 'Your reasoning' }).inputValue(), '');
  await registry.getByRole('button', { name: 'Revise', exact: true }).click();
  await registry
    .getByRole('textbox', { name: 'Your revision for registry' })
    .fill('Checked registry evidence.');
  await combined.route('**/sessions/*/draft', (route) => route.abort());
  await combined.getByRole('button', { name: 'Save draft' }).click();
  await combined.getByRole('alert').waitFor();
  assert.equal(
    await registry.getByRole('textbox', { name: 'Your revision for registry' }).inputValue(),
    'Checked registry evidence.',
  );
  await combined.unroute('**/sessions/*/draft');
  await registry.getByRole('button', { name: 'Add to findings' }).click();
  await combined.getByRole('button', { name: 'Save draft' }).click();
  await combined.locator('.save-status').getByText('Saved on server', { exact: true }).waitFor();
  await combined.reload();
  assert.equal(
    await registry.getByRole('textbox', { name: 'Your revision for registry' }).inputValue(),
    'Checked registry evidence.',
  );
  assert.equal(
    await registry
      .getByRole('button', { name: 'Revise', exact: true })
      .getAttribute('aria-pressed'),
    'true',
  );
  await combined.getByRole('button', { name: 'Finalise findings' }).click();
  await combined.getByRole('button', { name: 'Confirm finalisation' }).click();
  await combined.getByText('Final report locked', { exact: true }).waitFor();
  assert.deepEqual(
    reviewResponses.map((response) => response.status()),
    [200, 200, 200],
  );
  assert.deepEqual(
    reviewResponses.map((response) => response.request().postDataJSON().decision),
    ['reject', 'accept', 'modify'],
  );
  await combined.reload();
  assert.equal(
    await registry.getByRole('textbox', { name: 'Your revision for registry' }).isEnabled(),
    false,
  );
  assert.equal(
    await combined.getByRole('textbox', { name: 'Your reasoning' }).inputValue(),
    'Checked registry evidence.',
  );
  assert.equal(
    await registry.getByRole('button', { name: 'Accept', exact: true }).isEnabled(),
    false,
  );

  const automated = await context.newPage();
  if (process.env.SOC_TEST_CONDITION_B === 'fixture') {
    await automated.goto(baseUrl + '/?case=case_01&mode=B');
    await automated.getByRole('heading', { name: 'Automated output' }).waitFor();
    await automated.getByText('Finalised on server', { exact: true }).waitFor();
    assert.equal(await automated.getByRole('textbox', { name: 'Your reasoning' }).count(), 0);
    await automated.getByText('Synthetic browser test report.', { exact: true }).waitFor();
    const fixedSession = new URL(automated.url());
    fixedSession.searchParams.set('mode', 'C');
    await automated.goto(fixedSession.href);
    await automated.getByRole('heading', { name: 'Automated output' }).waitFor();
    assert.equal(await automated.getByRole('region', { name: 'AI advice' }).count(), 0);
  }
  await automated.goto(baseUrl + '/?case=case_01&session=invalid');
  await automated.getByRole('heading', { name: 'Case unavailable' }).waitFor();

  if (process.env.SOC_TEST_CONDITION_B === 'true') {
    const conditionB = await context.newPage();
    conditionB.setDefaultTimeout(360_000);
    await conditionB.goto(baseUrl);
    await conditionB.getByLabel('Evidence source').selectOption('connected');
    await conditionB.getByLabel('Condition').selectOption('B');
    await conditionB.getByLabel('Run one-record Condition B smoke test').check();
    await conditionB.getByRole('button', { name: 'Open connected session' }).click();
    await conditionB.getByText('Model summary', { exact: true }).waitFor();
    await conditionB
      .getByText(/Configured AI-only analysis from nvidia\/nemotron-3-ultra-550b-a55b:free/)
      .waitFor();
    const summary = await conditionB.locator('.automated-result p').nth(1).textContent();
    assert.ok(summary?.trim(), 'Condition B should display the generated model summary.');
    await conditionB
      .getByRole('note')
      .getByText(/only one Case 1 record was analyzed/)
      .waitFor();
    console.log('OpenRouter Condition B smoke test passed and displayed its report.');
  }

  console.log(
    'Connected browser flow passed, including Mode C advice, evidence links, retry, review, saving, two-tab conflict and reload.',
  );
} finally {
  await browser.close();
}
