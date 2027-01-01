import {
  apply,
  countOptions,
  type Facet,
  FACETS,
  type Item,
  parseState,
  serializeState,
  type Sort,
  SORTS,
  type State,
} from '@/lib/explorer';

const PAGE = 50;

const start = async (form: HTMLFormElement): Promise<void> => {
  const list = document.querySelector<HTMLOListElement>('[data-results]');
  const summary = document.querySelector<HTMLElement>('[data-summary]');
  const more = document.querySelector<HTMLButtonElement>('[data-more]');
  const empty = document.querySelector<HTMLElement>('[data-empty]');
  const clear = [...document.querySelectorAll<HTMLButtonElement>('[data-clear]')];
  const query = form.querySelector<HTMLInputElement>('input[name="q"]');
  const sort = form.querySelector<HTMLSelectElement>('select[name="sort"]');
  if (!list || !summary || !more || !empty || !query || !sort) return;

  const selects = new Map<Facet, HTMLSelectElement>();
  for (const facet of FACETS) {
    const select = form.querySelector<HTMLSelectElement>(`select[name="${facet}"]`);
    if (select) selects.set(facet, select);
  }
  const names = new Map(
    [...selects].map(([facet, select]) => [
      facet,
      new Map([...select.options].map((o) => [o.value, o.dataset['name'] ?? o.text])),
    ]),
  );

  const response = await fetch(form.dataset['index'] ?? '');
  if (!response.ok) throw new Error(`Index not available (${response.status})`);
  const items = (await response.json()) as Item[];
  const rows = new Map(
    [...list.querySelectorAll<HTMLLIElement>('li[data-id]')].map((li) => [li.dataset['id'], li]),
  );

  let state = parseState(new URLSearchParams(location.search));
  let limit = PAGE;

  const render = (): void => {
    query.value = state.query;
    sort.value = state.sort;
    for (const [facet, select] of selects) {
      const counts = countOptions(items, state, facet);
      const chosen = state.filters[facet] ?? '';
      for (const option of select.options) {
        if (!option.value) continue;
        const count = counts.get(option.value) ?? 0;
        option.text = `${names.get(facet)?.get(option.value) ?? option.value} (${count})`;
        option.disabled = count === 0 && option.value !== chosen;
      }
      select.value = chosen;
      // An address can carry a value that no longer exists.
      if (select.value !== chosen) select.value = '';
    }
    const found = apply(items, state);
    const visible = found.slice(0, limit).flatMap((item) => rows.get(item.id) ?? []);
    list.replaceChildren(...visible);
    const active = Boolean(state.query.trim()) || Object.keys(state.filters).length > 0;
    summary.textContent =
      found.length === items.length
        ? `${items.length} resources`
        : `${found.length} of ${items.length} resources`;
    for (const button of clear) button.hidden = !active;
    empty.hidden = found.length > 0;
    more.hidden = found.length <= limit;
    more.textContent = `Show ${Math.min(PAGE, found.length - limit)} more`;
  };

  const update = (next: State, push: boolean): void => {
    state = next;
    limit = PAGE;
    const search = serializeState(state);
    const address = `${location.pathname}${search ? `?${search}` : ''}`;
    if (push) history.pushState(null, '', address);
    else history.replaceState(null, '', address);
    render();
  };

  const read = (): State => {
    const filters: State['filters'] = {};
    for (const [facet, select] of selects) if (select.value) filters[facet] = select.value;
    const chosen = SORTS.includes(sort.value as Sort) ? (sort.value as Sort) : 'published';
    return { query: query.value, sort: chosen, filters };
  };

  form.addEventListener('change', (event) => {
    if (event.target !== query) update(read(), true);
  });
  query.addEventListener('input', () => {
    const next = read();
    // Typing a query asks for the best matches; clearing it goes back to the newest.
    if (!state.query.trim() && next.query.trim()) next.sort = 'relevance';
    if (state.query.trim() && !next.query.trim() && next.sort === 'relevance')
      next.sort = 'published';
    update(next, false);
  });
  form.addEventListener('submit', (event) => event.preventDefault());
  for (const button of clear)
    button.addEventListener('click', () => {
      update({ query: '', sort: 'published', filters: {} }, true);
      query.focus();
    });
  more.addEventListener('click', () => {
    const first = limit;
    limit += PAGE;
    render();
    list.children[first]?.querySelector('a')?.focus();
  });
  addEventListener('popstate', () => {
    state = parseState(new URLSearchParams(location.search));
    limit = PAGE;
    render();
  });

  render();
  form.hidden = false;
  form.dataset['ready'] = 'true';
};

const form = document.querySelector<HTMLFormElement>('form[data-index]');
if (form)
  start(form).catch((error: unknown) => {
    console.error(error);
    const summary = document.querySelector<HTMLElement>('[data-summary]');
    if (summary)
      summary.textContent =
        'The filters could not load. The full list is below; reload to try again.';
  });

export {};
