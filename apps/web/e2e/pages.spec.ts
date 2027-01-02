import AxeBuilder from '@axe-core/playwright';
import { expect, test } from './fixtures';

const PAGES = [
  '/',
  '/domains/',
  '/domains/ai-protocol-security/',
  '/resources/?domain=llm-security',
  '/resources/arxiv-2310-17688/',
  '/resources/web-this-voice-does-not-exist-com-228b8b0c/',
  '/threats/',
  '/threats/tool-poisoning/',
  '/threats/server-side-request-forgery/',
  '/controls/',
  '/controls/egress-control/',
  '/architecture/',
  '/architecture/mcp-integration/',
  '/frameworks/',
  '/frameworks/mitre-atlas/',
  '/frameworks/cwe/',
  '/incidents/',
  '/search/?q=mcp',
  '/data/',
  '/about/',
];

for (const theme of ['light', 'dark'] as const) {
  test.describe(theme, () => {
    test.use({ colorScheme: theme });
    for (const path of PAGES) {
      test(`${path} is accessible and fits the screen`, async ({ page }) => {
        await page.goto(path);
        await expect(page.locator('h1')).toHaveCount(1);
        const overflow = await page.evaluate(
          () => document.documentElement.scrollWidth - document.documentElement.clientWidth,
        );
        expect(overflow).toBe(0);
        const { violations } = await new AxeBuilder({ page })
          .withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'])
          .analyze();
        expect(violations.map((v) => [v.id, v.nodes.map((n) => n.target)])).toEqual([]);
      });
    }
  });
}
