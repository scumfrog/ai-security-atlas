const BASE = import.meta.env.BASE_URL.replace(/\/$/, '');

/** Site path that also works when the site is served under a base path. */
export const href = (path: string): string => `${BASE}${path}`;

const PAGES: Record<string, (id: string) => string> = {
  resource: (id) => `/resources/${id}/`,
  threat: (id) => `/threats/${id}/`,
  control: (id) => `/controls/${id}/`,
  pattern: (id) => `/architecture/${id}/`,
  framework: (id) => `/frameworks/${id}/`,
  component: (id) => `/architecture/#component-${id}`,
  incident: (id) => `/incidents/#${id}`,
  requirement: (id) => `/frameworks/${id.replace('/', '/#')}`,
  topic: (id) => `/domains/${id.replace('/', '/#')}`,
  domain: (id) => `/domains/${id}/`,
};

/** Page or anchor of an entity reference such as `threat:tool-poisoning`. */
export const refHref = (ref: string): string => {
  const [kind = '', id = ''] = split(ref);
  const page = PAGES[kind];
  if (!page) throw new Error(`No page for ${ref}`);
  return href(page(id));
};

export const split = (ref: string): [string, string] => {
  const at = ref.indexOf(':');
  return [ref.slice(0, at), ref.slice(at + 1)];
};

/** Short name of a source address: its site and the last part of its path. */
export const sourceLabel = (url: string): string => {
  const { hostname, pathname } = new URL(url);
  const last = pathname.split('/').findLast((part) => part !== '');
  const site = hostname.replace(/^www\./, '');
  return last ? `${site}: ${decodeURIComponent(last)}` : site;
};

export const REPOSITORY_URL = 'https://github.com/scumfrog/ai-security-atlas';
export const REPORT_URL = `${REPOSITORY_URL}/issues/new/choose`;
