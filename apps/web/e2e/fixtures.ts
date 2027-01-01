import { readFileSync } from 'node:fs';
import { test as base } from '@playwright/test';

export { expect } from '@playwright/test';

/** Fails a test on any page error or blocked resource, CSP violations included. */
export const test = base.extend<{ cleanConsole: undefined }>({
  cleanConsole: [
    async ({ page }, use) => {
      const problems: string[] = [];
      page.on('pageerror', (error) => problems.push(error.message));
      page.on('console', (message) => {
        if (message.type() === 'error') problems.push(message.text());
      });
      await use(undefined);
      if (problems.length) throw new Error(`Errors in the page:\n${problems.join('\n')}`);
    },
    { auto: true },
  ],
});

/** Items of an export, to compare the pages with the real data. */
export const items = <T>(name: string): T[] =>
  (JSON.parse(readFileSync(`public/exports/v1/${name}.json`, 'utf8')) as { items: T[] }).items;
