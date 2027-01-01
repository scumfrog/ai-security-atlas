import { describe, expect, it } from 'vitest';
import {
  apply,
  countOptions,
  type Item,
  NONE,
  parseState,
  serializeState,
  type State,
} from './explorer';

const item = (id: string, overrides: Partial<Item> = {}): Item => ({
  id,
  title: id,
  text: '',
  domain: ['llm-security'],
  type: 'article',
  year: '2024',
  source: 'arxiv',
  tag: [],
  review: 'imported',
  lifecycle: 'active',
  framework: [],
  maturity: 'unknown',
  evidence: 'preprint',
  published: '2024-01',
  added: '2027-01-01',
  verified: null,
  ...overrides,
});

const items = [
  item('Prompt injection survey', { type: 'research-paper', published: '2023-05', year: '2023' }),
  item('Scanner', { text: 'Finds prompt injection', tag: ['mcp'], domain: ['a', 'b'] }),
  item('Détection', { domain: [], published: null, year: null }),
];
const state = (overrides: Partial<State> = {}): State => ({
  query: '',
  sort: 'title',
  filters: {},
  ...overrides,
});
const ids = (found: Item[]) => found.map((i) => i.id);

describe('address', () => {
  it('survives a round trip', () => {
    const text = 'q=mcp+server&domain=llm-security&year=2024&sort=title';
    expect(serializeState(parseState(new URLSearchParams(text)))).toBe(text);
  });
  it('ignores unknown parameters and sorts', () => {
    const parsed = parseState(new URLSearchParams('sort=evil&other=1'));
    expect(parsed).toEqual({ query: '', sort: 'published', filters: {} });
    expect(serializeState(parsed)).toBe('');
  });
  it('sorts by relevance when there is a query', () => {
    expect(parseState(new URLSearchParams('q=x')).sort).toBe('relevance');
  });
});

describe('results', () => {
  it('requires every term and ranks titles first', () => {
    const found = apply(items, state({ query: 'prompt injection', sort: 'relevance' }));
    expect(ids(found)).toEqual(['Prompt injection survey', 'Scanner']);
    expect(apply(items, state({ query: 'prompt missing' }))).toEqual([]);
  });
  it('ignores accents and case', () => {
    expect(ids(apply(items, state({ query: 'DETECTION' })))).toEqual(['Détection']);
  });
  it('combines filters', () => {
    const filters = { domain: 'b', tag: 'mcp' };
    expect(ids(apply(items, state({ filters })))).toEqual(['Scanner']);
    expect(apply(items, state({ filters: { ...filters, type: 'research-paper' } }))).toEqual([]);
  });
  it('finds records without a value', () => {
    expect(ids(apply(items, state({ filters: { domain: NONE } })))).toEqual(['Détection']);
  });
  it('puts undated records last', () => {
    expect(ids(apply(items, state({ sort: 'published' }))).at(-1)).toBe('Détection');
  });
  it('treats special characters as text', () => {
    expect(apply(items, state({ query: '.*(' }))).toEqual([]);
  });
});

it('counts options with the other filters applied', () => {
  const counts = countOptions(
    items,
    state({ filters: { domain: 'a', type: 'article' } }),
    'domain',
  );
  expect(Object.fromEntries(counts)).toEqual({ a: 1, b: 1, [NONE]: 1 });
});
