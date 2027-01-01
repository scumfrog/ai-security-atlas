import { readdirSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { expect, test } from './fixtures';

// Reads the built files directly: 700 pages are too many to visit one by one.
test('every internal link and anchor exists', () => {
  const pages = new Map<string, { ids: Set<string>; links: string[] }>();
  for (const file of readdirSync('dist', { recursive: true, encoding: 'utf8' })) {
    if (!file.endsWith('.html')) continue;
    const html = readFileSync(join('dist', file), 'utf8');
    const path = `/${file}`.replace(/index\.html$/, '');
    pages.set(path, {
      ids: new Set([...html.matchAll(/\sid="([^"]+)"/g)].map((m) => m[1] ?? '')),
      links: [...html.matchAll(/<a\s[^>]*?href="([^"]+)"/g)].map((m) => m[1] ?? ''),
    });
  }
  const files = new Set(
    readdirSync('dist', { recursive: true, encoding: 'utf8' }).map((file) => `/${file}`),
  );
  const broken = new Set<string>();
  for (const [from, { links }] of pages)
    for (const link of links) {
      if (/^https?:/.test(link)) continue;
      const url = new URL(link.replaceAll('&#38;', '&'), `http://site${from}`);
      const target = pages.get(url.pathname);
      const anchor = decodeURIComponent(url.hash.slice(1));
      if (!target ? !files.has(url.pathname) : anchor && !target.ids.has(anchor))
        broken.add(`${from} -> ${link}`);
    }
  expect([...broken]).toEqual([]);
  expect(pages.size).toBeGreaterThan(600);
});
