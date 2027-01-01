import { getAtlas, type Link } from './atlas';

export type TraceHue = 'accent' | 'incident' | 'component' | 'control' | 'tool' | 'framework';

export interface TraceColumn {
  title: string;
  anchor: string;
  hue: TraceHue;
  links: Link[];
  empty: string;
}

/** Everything connected to a threat, in the order a reader would follow it. */
export const traceOf = async (threat: string): Promise<TraceColumn[]> => {
  const atlas = await getAtlas();
  const ref = `threat:${threat}`;
  const published = (link: Link) =>
    atlas.resource.get(link.ref.slice('resource:'.length))?.publication_date ?? '';
  return [
    {
      title: 'Research',
      anchor: 'research',
      hue: 'accent',
      links: atlas
        .from(ref, 'describes', 'resource')
        .sort((a, b) => published(b).localeCompare(published(a))),
      empty: 'No resource linked yet.',
    },
    {
      title: 'Documented cases',
      anchor: 'cases',
      hue: 'incident',
      links: atlas
        .from(ref, 'demonstrates', 'incident')
        .sort((a, b) =>
          (atlas.incident.get(b.ref.slice(9))?.occurred ?? '').localeCompare(
            atlas.incident.get(a.ref.slice(9))?.occurred ?? '',
          ),
        ),
      empty: 'No case linked yet.',
    },
    {
      title: 'Affected components',
      anchor: 'components',
      hue: 'component',
      links: atlas.to(ref, 'affects', 'component'),
      empty: 'No component linked yet.',
    },
    {
      title: 'Controls',
      anchor: 'controls',
      hue: 'control',
      links: atlas.to(ref, 'mitigated-by', 'control'),
      empty: 'No control linked yet.',
    },
    {
      title: 'Evaluation tools',
      anchor: 'tools',
      hue: 'tool',
      links: atlas.from(ref, 'evaluates', 'resource'),
      empty: 'No tool linked yet.',
    },
    {
      title: 'Framework references',
      anchor: 'frameworks',
      hue: 'framework',
      links: atlas.to(ref, 'maps-to', 'requirement'),
      empty: 'No reference mapped yet.',
    },
  ];
};
