/** Filtering and sorting of the resource explorer. Pure, so it can be tested without a page. */

export interface Item {
  id: string;
  title: string;
  text: string;
  domain: string[];
  type: string;
  year: string | null;
  source: string;
  tag: string[];
  review: string;
  lifecycle: string;
  framework: string[];
  maturity: string;
  evidence: string;
  published: string | null;
  added: string;
  verified: string | null;
}

export const FACETS = [
  'domain',
  'type',
  'year',
  'source',
  'tag',
  'review',
  'lifecycle',
  'framework',
  'maturity',
  'evidence',
] as const;
export type Facet = (typeof FACETS)[number];

export const SORTS = ['relevance', 'published', 'added', 'verified', 'title'] as const;
export type Sort = (typeof SORTS)[number];

/** Value used for records without a value, such as resources with no domain. */
export const NONE = 'none';

export interface State {
  query: string;
  sort: Sort;
  filters: Partial<Record<Facet, string>>;
}

const isSort = (value: string | null): value is Sort => SORTS.includes(value as Sort);

/** Reads the state from the page address. Unknown values are ignored. */
export const parseState = (params: URLSearchParams): State => {
  const filters: State['filters'] = {};
  for (const facet of FACETS) {
    const value = params.get(facet);
    if (value) filters[facet] = value;
  }
  const query = (params.get('q') ?? '').slice(0, 200);
  const sort = params.get('sort');
  return { query, filters, sort: isSort(sort) ? sort : defaultSort(query) };
};

const defaultSort = (query: string): Sort => (query.trim() ? 'relevance' : 'published');

/** Writes only what differs from the defaults, so plain addresses stay short. */
export const serializeState = (state: State): string => {
  const params = new URLSearchParams();
  if (state.query.trim()) params.set('q', state.query.trim());
  for (const facet of FACETS) {
    const value = state.filters[facet];
    if (value) params.set(facet, value);
  }
  if (state.sort !== defaultSort(state.query)) params.set('sort', state.sort);
  return params.toString();
};

const values = (item: Item, facet: Facet): string[] => {
  const value = item[facet];
  if (Array.isArray(value)) return value.length ? value : [NONE];
  return [value ?? NONE];
};

const fold = (text: string): string =>
  text
    .normalize('NFKD')
    .replace(/\p{Diacritic}/gu, '')
    .toLowerCase();

const terms = (query: string): string[] => fold(query).split(/\s+/).filter(Boolean);

/** Every term must appear. Matches in the title, above all at a word start, weigh more. */
export const score = (item: Item, query: string): number => {
  const title = fold(item.title);
  const text = fold(item.text);
  let total = 0;
  for (const term of terms(query)) {
    if (title.startsWith(term) || title.includes(` ${term}`)) total += 6;
    else if (title.includes(term)) total += 4;
    else if (text.includes(term)) total += 1;
    else return 0;
  }
  return total;
};

const matches = (item: Item, state: State, except?: Facet): boolean =>
  FACETS.every((facet) => {
    const wanted = state.filters[facet];
    return !wanted || facet === except || values(item, facet).includes(wanted);
  });

const searched = (items: Item[], query: string): Item[] =>
  terms(query).length ? items.filter((item) => score(item, query) > 0) : items;

const newest = (a: string | null, b: string | null): number => (b ?? '').localeCompare(a ?? '');
const byTitle = (a: Item, b: Item): number =>
  a.title.localeCompare(b.title, 'en') || a.id.localeCompare(b.id);

export const apply = (items: Item[], state: State): Item[] => {
  const found = searched(items, state.query).filter((item) => matches(item, state));
  const scores = new Map(found.map((item) => [item.id, score(item, state.query)]));
  const compare: Record<Sort, (a: Item, b: Item) => number> = {
    relevance: (a, b) =>
      (scores.get(b.id) ?? 0) - (scores.get(a.id) ?? 0) || newest(a.published, b.published),
    published: (a, b) => newest(a.published, b.published),
    added: (a, b) => newest(a.added, b.added),
    verified: (a, b) => newest(a.verified, b.verified),
    title: byTitle,
  };
  return found.sort((a, b) => compare[state.sort](a, b) || byTitle(a, b));
};

/** How many results each option would give with the other filters as they are. */
export const countOptions = (items: Item[], state: State, facet: Facet): Map<string, number> => {
  const counts = new Map<string, number>();
  for (const item of searched(items, state.query)) {
    if (!matches(item, state, facet)) continue;
    for (const value of values(item, facet)) counts.set(value, (counts.get(value) ?? 0) + 1);
  }
  return counts;
};
