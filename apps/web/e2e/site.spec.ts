import { expect, items, test } from './fixtures';

interface Resource {
  id: string;
  title: string;
  url: string;
  primary_category: string | null;
  secondary_categories: string[];
}
const resources = items<Resource>('resources');
const summary = '[data-summary]';

test('homepage figures match the records', async ({ page }) => {
  await page.goto('/');
  const figure = (name: string) =>
    page.locator('dl > div').filter({ hasText: name }).locator('dd').innerText();
  expect(
    Number(await figure('resources').catch(() => page.locator('dl dd').first().innerText())),
  ).toBe(resources.length);
  expect(Number(await figure('security domains'))).toBe(items('taxonomy').length);
});

test('filters combine, live in the address and survive a reload', async ({ page }) => {
  await page.goto('/resources/');
  await expect(page.locator('form[data-ready]')).toBeVisible();
  await page.getByLabel('Security domain').selectOption('llm-security');
  const expected = resources.filter((r) =>
    [r.primary_category, ...r.secondary_categories].includes('llm-security'),
  ).length;
  await expect(page.locator(summary)).toHaveText(`${expected} of ${resources.length} resources`);

  await page.getByLabel('Type', { exact: true }).selectOption('research-paper');
  await page.getByLabel('Title, description or tag').fill('injection');
  await expect(page).toHaveURL(/domain=llm-security.*type=research-paper|q=injection/);
  const text = await page.locator(summary).innerText();
  await page.reload();
  await expect(page.locator(summary)).toHaveText(text);
  await expect(page.getByLabel('Security domain')).toHaveValue('llm-security');

  await page.getByRole('button', { name: 'Clear filters' }).first().click();
  await expect(page.locator(summary)).toHaveText(`${resources.length} resources`);
  await page.goBack();
  await expect(page.getByLabel('Security domain')).toHaveValue('llm-security');
});

test('sorting by title reorders the list', async ({ page }) => {
  await page.goto('/resources/?sort=title');
  const sorted = resources.map((r) => r.title).sort((a, b) => a.localeCompare(b, 'en'));
  await expect(page.locator('[data-results] li a').first()).toHaveText(sorted[0] ?? '');
});

test('an empty result offers a way back', async ({ page }) => {
  await page.goto('/resources/?q=zzzzqqq');
  await expect(page.getByText('No resource matches these filters.')).toBeVisible();
  await page.getByRole('button', { name: 'Clear filters' }).last().click();
  await expect(page.locator(summary)).toHaveText(`${resources.length} resources`);
});

test('full-text search finds pages of every kind', async ({ page }) => {
  await page.goto('/');
  await page.getByRole('searchbox').fill('tool poisoning');
  await page.keyboard.press('Enter');
  await expect(page).toHaveURL(/\/search\/\?q=tool\+poisoning/);
  await page.getByLabel('Kind').selectOption('Threat');
  await page.getByRole('link', { name: 'Tool poisoning', exact: true }).click();
  await expect(page).toHaveURL(/\/threats\/tool-poisoning\/$/);
});

test('a query is shown as text, never as markup', async ({ page }) => {
  const attack = '<img src=x onerror=alert(1)>';
  await page.goto(`/search/?q=${encodeURIComponent(attack)}`);
  await expect(page.getByRole('status')).toContainText(attack);
  await expect(page.locator('main img')).toHaveCount(0);
});

test('an MCP risk leads from the evidence to the framework requirement', async ({ page }) => {
  await page.goto('/architecture/mcp-integration/');
  await page.getByRole('link', { name: 'Tool poisoning' }).first().click();
  for (const step of ['Documented cases', 'Affected components', 'Controls', 'Evaluation tools'])
    await expect(
      page.getByRole('heading', { name: new RegExp(`^${step} [1-9]`) }).first(),
    ).toBeVisible();
  await page.getByRole('link', { name: 'MCP03:2025 Tool Poisoning' }).last().click();
  await expect(page).toHaveURL(/\/frameworks\/owasp-mcp-top-10\/#MCP03:2025$/);
  await expect(page.locator('[id="MCP03:2025"]')).toBeInViewport();
});

test('resource pages link out safely and show provenance', async ({ page }) => {
  const resource = resources[0];
  if (!resource) throw new Error('No resources');
  await page.goto(`/resources/${resource.id}/`);
  const link = page.getByRole('link', { name: /^Open on / });
  await expect(link).toHaveAttribute('href', resource.url);
  await expect(link).toHaveAttribute('rel', /noopener noreferrer/);
  await expect(page.getByRole('heading', { name: 'Provenance' })).toBeVisible();
  await expect(page.getByRole('heading', { name: 'Review history' })).toBeVisible();
});

test('the theme choice persists', async ({ page }) => {
  await page.goto('/');
  await page.getByRole('button', { name: 'Dark theme' }).click();
  await page.goto('/domains/');
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark');
});

test('pages ask not to be indexed and carry a policy without inline code', async ({ page }) => {
  await page.goto('/');
  await expect(page.locator('meta[name="robots"]')).toHaveAttribute('content', /noindex/);
  const policy = await page
    .locator('meta[http-equiv="content-security-policy"]')
    .getAttribute('content');
  expect(policy).toContain("default-src 'none'");
  expect(policy).not.toContain('unsafe-inline');
});

test('a curated record links the sources it was compared with', async ({ page }) => {
  await page.goto('/threats/tool-poisoning/');
  await expect(page.locator('[data-sources] a')).toHaveAttribute(
    'href',
    'https://atlas.mitre.org/techniques/AML.T0110',
  );
  await page.goto('/threats/server-side-request-forgery/');
  await expect(page.locator('[data-sources] a')).toHaveCount(2);
});

test('weaker links are shown apart from direct ones, with the reason', async ({ page }) => {
  await page.goto('/threats/server-side-request-forgery/');
  const section = (name: string) => page.getByRole('region', { name });
  await expect(section('Framework references').first()).toContainText('CWE-918');
  await expect(section('Related framework references')).toContainText('AML.T0122');
  await expect(section('Related framework references')).toContainText('any remote service');
  await expect(section('Controls that limit the impact')).toContainText('Isolate the network');
  await page.goto('/frameworks/mitre-atlas/');
  await expect(page.locator('[id="AML.T0099"]')).toContainText(
    'can enable Indirect prompt injection',
  );
});

test('a link approved by a person is told apart from the proposals', async ({ page }) => {
  await page.goto('/threats/tool-poisoning/');
  const row = (code: string) =>
    page
      .getByRole('region', { name: 'Framework references' })
      .getByRole('listitem')
      .filter({ hasText: code });
  await expect(row('ASI02')).toContainText('Reviewed');
  await expect(row('MCP03')).toContainText('Pending review');
});

test('detection is shown apart from the controls that reduce a threat', async ({ page }) => {
  await page.goto('/threats/tool-misuse/');
  const section = (id: string) => page.locator(`section[aria-labelledby="${id}"]`);
  await expect(section('detection')).toContainText('Record and monitor');
  await expect(section('controls')).toContainText('Validate agent inputs');
  await expect(section('controls')).not.toContainText('Record and monitor');
  await page.goto('/threats/');
  const row = page.getByRole('row').filter({ hasText: 'Unbounded consumption' });
  await expect(row).toContainText('Reviewed');
});

test('a control says how much of a framework entry it covers', async ({ page }) => {
  await page.goto('/controls/runtime-telemetry/');
  const section = (id: string) => page.locator(`section[aria-labelledby="${id}"]`);
  await expect(page.getByText('No threat linked yet.')).toHaveCount(0);
  await expect(section('frameworks')).toContainText('AML.M0024');
  await expect(section('partial')).toContainText('MEASURE-2.4');
  await expect(section('supports')).toContainText('MANAGE-4.1');
  await page.goto('/frameworks/nist-ai-rmf/');
  await expect(page.locator('[id="GOVERN-6"]')).toContainText('implemented in part by');
});

test('each recommendation shows its level, scope and source', async ({ page }) => {
  await page.goto('/architecture/mcp-integration/');
  const row = (text: string) =>
    page
      .getByRole('region', { name: 'Design considerations' })
      .getByRole('listitem')
      .filter({ hasText: text });
  await expect(row('Validate the Origin header')).toContainText('Must');
  await expect(row('Listen only on loopback')).toContainText('Should');
  await expect(row('Listen only on loopback')).toContainText('run locally');
  await expect(row('same model context')).toContainText('Design guidance');
  await expect(row('unverified metadata').getByRole('link')).toHaveAttribute('href', /discover$/);
  await expect(row('unverified metadata')).toContainText('Reviewed');
});

test('a reader can report an error', async ({ page }) => {
  await page.goto('/threats/');
  await expect(page.getByRole('link', { name: 'Report an error' })).toHaveAttribute(
    'href',
    'https://github.com/scumfrog/ai-security-atlas/issues/new/choose',
  );
});

test.describe('without JavaScript', () => {
  test.use({ javaScriptEnabled: false });
  test('the whole list can still be read', async ({ page }) => {
    await page.goto('/resources/');
    await expect(page.locator('[data-results] > li')).toHaveCount(resources.length);
  });
});
