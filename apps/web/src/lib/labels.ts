const SPECIAL: Record<string, string> = {
  'threat-intelligence': 'Threat intelligence',
  'red-team': 'Red teams',
  devsecops: 'DevSecOps engineers',
  'security-architect': 'Security architects',
  'security-engineer': 'Security engineers',
  'appsec-engineer': 'Application security engineers',
  researcher: 'Researchers',
  governance: 'Governance and risk',
  'arxiv-identifier': 'arXiv identifier',
  'iacr-identifier': 'IACR identifier',
  'url-path': 'URL of the publication',
  'peer-reviewed': 'Peer-reviewed',
  'ai-generated': 'AI-drafted',
};

/** Readable form of an identifier such as `research-paper`. */
export const label = (value: string): string => {
  const text = SPECIAL[value] ?? value.replaceAll('-', ' ');
  return text.charAt(0).toUpperCase() + text.slice(1);
};

const MONTHS = 'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split(' ');

/** Formats YYYY, YYYY-MM or YYYY-MM-DD without inventing the missing parts. */
export const formatDate = (value: string): string => {
  const [year = '', month, day] = value.split('-');
  if (!month) return year;
  const name = MONTHS[Number(month) - 1] ?? month;
  return day ? `${Number(day)} ${name} ${year}` : `${name} ${year}`;
};

export const plural = (count: number, one: string, many = `${one}s`): string =>
  `${count.toLocaleString('en')} ${count === 1 ? one : many}`;
