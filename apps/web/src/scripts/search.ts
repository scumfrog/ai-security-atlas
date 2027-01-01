interface PagefindResult {
  data: () => Promise<{
    url: string;
    meta: { title?: string };
    excerpt: string;
    filters: { kind?: string[] };
  }>;
}
interface Pagefind {
  init: () => Promise<void>;
  options: (options: { baseUrl: string; excerptLength: number }) => Promise<void>;
  search: (
    query: string,
    options: { filters: Record<string, string> },
  ) => Promise<{ results: PagefindResult[] }>;
  filters: () => Promise<{ kind?: Record<string, number> }>;
}

const PAGE = 15;
const root = document.querySelector<HTMLElement>('[data-search]');
const input = root?.querySelector<HTMLInputElement>('input[name="q"]');
const kind = root?.querySelector<HTMLSelectElement>('select[name="kind"]');
const list = root?.querySelector<HTMLOListElement>('ol');
const status = root?.querySelector<HTMLElement>('[role="status"]');
const more = root?.querySelector<HTMLButtonElement>('[data-more]');

/** Pagefind marks matches with <mark>. Everything else in the excerpt is treated as text. */
const excerptNodes = (excerpt: string): Node[] => {
  const decoder = new DOMParser().parseFromString(excerpt, 'text/html');
  return [...decoder.body.childNodes].map((node) => {
    const text = node.textContent ?? '';
    if (node.nodeName !== 'MARK') return document.createTextNode(text);
    const mark = document.createElement('mark');
    mark.textContent = text;
    return mark;
  });
};

const start = async (): Promise<void> => {
  if (!root || !input || !kind || !list || !status || !more) return;
  const base = root.dataset['base'] ?? '/';
  const pagefind = (await import(/* @vite-ignore */ `${base}pagefind/pagefind.js`)) as Pagefind;
  await pagefind.options({ baseUrl: base, excerptLength: 28 });
  await pagefind.init();

  let run = 0;
  let results: PagefindResult[] = [];
  let shown = 0;

  const append = async (): Promise<void> => {
    const current = run;
    const batch = await Promise.all(results.slice(shown, shown + PAGE).map((r) => r.data()));
    if (current !== run) return;
    for (const { url, meta, excerpt, filters } of batch) {
      const item = document.createElement('li');
      item.className = 'py-3';
      const link = document.createElement('a');
      link.href = url;
      link.className = 'link font-medium wrap-anywhere';
      link.textContent = meta.title ?? url;
      const type = document.createElement('span');
      type.className = 'text-muted ml-3 text-sm';
      type.textContent = filters.kind?.[0] ?? '';
      const text = document.createElement('p');
      text.className = 'max-w-prose wrap-anywhere';
      text.append(...excerptNodes(excerpt));
      item.append(link, type, text);
      list.append(item);
    }
    shown += batch.length;
    more.hidden = shown >= results.length;
  };

  const search = async (): Promise<void> => {
    const current = ++run;
    const query = input.value.trim();
    const params = new URLSearchParams();
    if (query) params.set('q', query);
    if (kind.value) params.set('kind', kind.value);
    const text = params.toString();
    history.replaceState(null, '', `${location.pathname}${text ? `?${text}` : ''}`);
    if (!query) {
      list.replaceChildren();
      more.hidden = true;
      status.textContent = 'Type a word to search.';
      return;
    }
    const found = await pagefind.search(query, {
      filters: kind.value ? { kind: kind.value } : {},
    });
    if (current !== run) return;
    results = found.results;
    shown = 0;
    list.replaceChildren();
    status.textContent = results.length
      ? `${results.length} ${results.length === 1 ? 'result' : 'results'} for “${query}”`
      : `Nothing found for “${query}”. Try fewer or more general words.`;
    await append();
  };

  const params = new URLSearchParams(location.search);
  input.value = (params.get('q') ?? '').slice(0, 200);
  const wanted = params.get('kind') ?? '';
  if ([...kind.options].some((option) => option.value === wanted)) kind.value = wanted;

  let timer = 0;
  input.addEventListener('input', () => {
    clearTimeout(timer);
    timer = window.setTimeout(() => void search(), 150);
  });
  kind.addEventListener('change', () => void search());
  root.querySelector('form')?.addEventListener('submit', (event) => {
    event.preventDefault();
    void search();
  });
  more.addEventListener('click', () => void append());
  await search();
};

start().catch((error: unknown) => {
  console.error(error);
  if (status)
    status.textContent =
      'The search index is not available. It exists only in the built site: run make build and make preview.';
});

export {};
