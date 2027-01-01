import { readdirSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { expect, items, test } from './fixtures';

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

test('every page says it is a draft and asks not to be indexed', () => {
  const wrong = readdirSync('dist', { recursive: true, encoding: 'utf8' }).filter((file) => {
    if (!file.endsWith('.html')) return false;
    const html = readFileSync(join('dist', file), 'utf8');
    return !html.includes('data-draft-notice') || !html.includes('content="noindex, nofollow"');
  });
  expect(wrong).toEqual([]);
});

test('no page links to an address that is no longer the original', () => {
  const gone = items<{ url: string; lifecycle_status: string }>('resources')
    .filter((r) => r.lifecycle_status === 'unavailable')
    .map((r) => `href="${r.url}"`);
  expect(gone.length).toBeGreaterThan(0);
  const linked = readdirSync('dist', { recursive: true, encoding: 'utf8' }).filter((file) => {
    if (!file.endsWith('.html')) return false;
    const html = readFileSync(join('dist', file), 'utf8');
    return gone.some((href) => html.includes(href));
  });
  expect(linked).toEqual([]);
});
