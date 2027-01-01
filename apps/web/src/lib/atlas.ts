import { type CollectionEntry, type CollectionKey, getCollection, getEntry } from 'astro:content';
import { split } from './urls';

export type Resource = CollectionEntry<'resources'>['data'];
export type Domain = CollectionEntry<'domains'>['data'];
export type Threat = CollectionEntry<'threats'>['data'];
export type Control = CollectionEntry<'controls'>['data'];
export type Pattern = CollectionEntry<'patterns'>['data'];
export type Component = CollectionEntry<'components'>['data'];
export type Framework = CollectionEntry<'frameworks'>['data'];
export type Incident = CollectionEntry<'incidents'>['data'];
export type Edge = CollectionEntry<'relationships'>['data'];

/** The other end of an edge, ready to display. */
export interface Link {
  ref: string;
  name: string;
  code: string | null;
  edge: Edge;
}

const all = async <K extends CollectionKey>(name: K): Promise<CollectionEntry<K>['data'][]> => {
  const entries = (await getCollection(name)) as CollectionEntry<K>[];
  const data = entries.map((entry) => entry.data) as (CollectionEntry<K>['data'] & {
    order: number;
  })[];
  return data.sort((a, b) => a.order - b.order);
};

const byId = <T extends { id: string }>(items: T[]) => new Map(items.map((i) => [i.id, i]));

const build = async () => {
  const [resources, domains, threats, controls, components, patterns, frameworks, incidents] =
    await Promise.all([
      all('resources'),
      all('domains'),
      all('threats'),
      all('controls'),
      all('components'),
      all('patterns'),
      all('frameworks'),
      all('incidents'),
    ]);
  const edges = await all('relationships');

  const names = new Map<string, { name: string; code: string | null }>();
  const register = (kind: string, items: { id: string; name: string }[]) => {
    for (const item of items) names.set(`${kind}:${item.id}`, { name: item.name, code: null });
  };
  register('threat', threats);
  register('control', controls);
  register('component', components);
  register('pattern', patterns);
  register('framework', frameworks);
  register('incident', incidents);
  for (const r of resources) names.set(`resource:${r.id}`, { name: r.title, code: null });
  for (const framework of frameworks)
    for (const r of framework.requirements)
      names.set(`requirement:${framework.id}/${r.id}`, { name: r.title, code: r.id });
  for (const domain of domains)
    for (const topic of domain.topics)
      names.set(`topic:${domain.id}/${topic.id}`, { name: topic.name, code: null });

  const outgoing = Map.groupBy(edges, (edge) => edge.source);
  const incoming = Map.groupBy(edges, (edge) => edge.target);

  const link = (ref: string, edge: Edge): Link => {
    const found = names.get(ref);
    if (!found) throw new Error(`Unknown entity ${ref}`);
    return { ref, ...found, edge };
  };
  /** Targets of the edges that leave `ref` with this type, optionally of one kind. */
  const to = (ref: string, type: string, kind?: string): Link[] =>
    (outgoing.get(ref) ?? [])
      .filter((e) => e.type === type && (!kind || split(e.target)[0] === kind))
      .map((e) => link(e.target, e));
  /** Sources of the edges that arrive at `ref` with this type. */
  const from = (ref: string, type: string, kind?: string): Link[] =>
    (incoming.get(ref) ?? [])
      .filter((e) => e.type === type && (!kind || split(e.source)[0] === kind))
      .map((e) => link(e.source, e));

  return {
    resources,
    domains,
    threats,
    controls,
    components,
    patterns,
    frameworks,
    incidents,
    edges,
    resource: byId(resources),
    domain: byId(domains),
    threat: byId(threats),
    control: byId(controls),
    component: byId(components),
    framework: byId(frameworks),
    incident: byId(incidents),
    topicName: (id: string) => names.get(`topic:${id}`)?.name ?? id,
    to,
    from,
  };
};

let cached: ReturnType<typeof build> | undefined;
/** The whole knowledge graph, indexed once per build. */
export const getAtlas = () => (cached ??= build());

export const getStats = async () => {
  const entry = await getEntry('stats', 'stats');
  if (!entry) throw new Error('Exports are missing. Run `make export`.');
  return entry.data;
};

/** Newest publication first; undated records last. */
export const byPublication = (a: Resource, b: Resource): number =>
  (b.publication_date ?? '').localeCompare(a.publication_date ?? '') ||
  a.title.localeCompare(b.title, 'en');
