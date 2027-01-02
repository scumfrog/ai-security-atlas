import { defineCollection } from 'astro:content';
import { file } from 'astro/loaders';
import { z } from 'astro/zod';

// The site reads the published exports, never the YAML records: one contract for everybody.
const EXPORTS = 'public/exports/v1';

type Row = Record<string, unknown>;

const exported = (name: string, id: (row: Row) => string = (row) => String(row['id'])) =>
  file(`${EXPORTS}/${name}.json`, {
    parser: (text) => {
      const { items } = JSON.parse(text) as { items: Row[] };
      return items.map((item, order) => ({ ...item, id: id(item), order }));
    },
  });

const order = z.number();
const httpUrl = z.string().regex(/^https?:\/\//);
const reviewStatus = z.enum([
  'imported',
  'pending-review',
  'reviewed',
  'verified',
  'needs-update',
  'rejected',
]);
const provenance = z.object({
  origin: z.string(),
  statement: z.string(),
  sources: z.array(httpUrl),
});
const curated = {
  id: z.string(),
  order,
  name: z.string(),
  summary: z.string(),
  review_status: reviewStatus,
  provenance,
};

const resources = defineCollection({
  loader: exported('resources'),
  schema: z.object({
    id: z.string(),
    order,
    title: z.string(),
    url: httpUrl,
    alternative_urls: z.array(httpUrl),
    description: z.string().nullable(),
    resource_type: z.string(),
    primary_category: z.string().nullable(),
    secondary_categories: z.array(z.string()),
    topics: z.array(z.string()),
    tags: z.array(z.string()),
    authors: z.array(z.string()),
    organization: z.string().nullable(),
    source: z.string(),
    source_name: z.string(),
    source_classification: z.string(),
    publication_date: z.string().nullable(),
    publication_date_basis: z.string().nullable(),
    last_updated: z.string().nullable(),
    date_added: z.string(),
    last_verified: z.string().nullable(),
    review_status: reviewStatus,
    lifecycle_status: z.string(),
    evidence: z.string(),
    confidence: z.string(),
    technical_maturity: z.string(),
    audience: z.array(z.string()),
    license: z.object({ record: z.string(), resource: z.string().nullable() }),
    classification: z.object({
      status: z.string(),
      method: z.string(),
      rules: z.array(z.string()),
    }),
    provenance: z.object({
      origin: z.string(),
      statement: z.string(),
      imported: z.object({ title: z.string(), description: z.string().nullable() }).nullable(),
      upstream: z
        .object({
          repository: httpUrl,
          first_imported_revision: z.string(),
          first_listed: z.string().nullable(),
          present: z.boolean(),
          placements: z.array(
            z.object({
              heading_path: z.array(z.string()),
              anchor_text: z.string(),
              original_url: z.string(),
              role: z.string(),
            }),
          ),
        })
        .nullable(),
    }),
    notes: z.array(z.string()),
    review_history: z.array(
      z.object({
        date: z.string(),
        actor: z.string(),
        action: z.string(),
        note: z.string().nullable(),
      }),
    ),
    frameworks: z.array(z.string()),
    similar_resources: z.array(z.string()),
  }),
});

const domains = defineCollection({
  loader: exported('taxonomy'),
  schema: z.object({
    id: z.string(),
    order,
    number: z.number(),
    name: z.string(),
    summary: z.string(),
    related: z.array(z.string()),
    topics: z.array(z.object({ id: z.string(), name: z.string() })),
  }),
});

const classified = { domains: z.array(z.string()), topics: z.array(z.string()) };

const threats = defineCollection({
  loader: exported('threats'),
  schema: z.object({ ...curated, ...classified }),
});

const controls = defineCollection({
  loader: exported('controls'),
  schema: z.object({
    ...curated,
    ...classified,
    function: z.string(),
    verification: z.string(),
  }),
});

const components = defineCollection({
  loader: exported('components'),
  schema: z.object({ ...curated, layer: z.string() }),
});

const patterns = defineCollection({
  loader: exported('patterns'),
  schema: z.object({
    ...curated,
    domains: z.array(z.string()),
    components: z.array(z.string()),
    trust_boundaries: z.array(
      z.object({ name: z.string(), between: z.array(z.string()), concern: z.string() }),
    ),
    assumptions: z.array(z.string()),
    threats: z.array(z.string()),
    controls: z.array(z.string()),
    guidance: z.array(
      z.object({
        text: z.string(),
        level: z.enum(['must', 'should', 'may', 'design-guidance']),
        applies_to: z.string().nullable(),
        review_status: reviewStatus,
        provenance,
      }),
    ),
    residual_risks: z.array(z.string()),
  }),
});

const frameworks = defineCollection({
  loader: exported('frameworks'),
  schema: z.object({
    id: z.string(),
    order,
    name: z.string(),
    publisher: z.string(),
    version: z.string(),
    url: httpUrl,
    summary: z.string(),
    coverage: z.string(),
    title_basis: z.string(),
    license_note: z.string(),
    catalog_source: z.object({
      url: httpUrl,
      revision: z.string().nullable(),
      retrieved: z.string(),
    }),
    domains: z.array(z.string()),
    requirements: z.array(
      z.object({
        id: z.string(),
        title: z.string(),
        kind: z.string(),
        url: httpUrl,
        parent: z.string().nullable(),
        groups: z.array(z.string()),
        mitigates: z.array(z.string()),
      }),
    ),
  }),
});

const incidents = defineCollection({
  loader: exported('incidents'),
  schema: z.object({
    id: z.string(),
    order,
    name: z.string(),
    kind: z.enum(['incident', 'exercise']),
    target: z.string().nullable(),
    occurred: z.string().nullable(),
    url: httpUrl,
    references: z.array(httpUrl),
  }),
});

const relationships = defineCollection({
  loader: exported(
    'relationships',
    (row) => `${String(row['source'])}|${String(row['type'])}|${String(row['target'])}`,
  ),
  schema: z.object({
    order,
    source: z.string(),
    type: z.string(),
    target: z.string(),
    review_status: reviewStatus,
    origin: z.string(),
    statement: z.string(),
  }),
});

const recentlyAdded = defineCollection({
  loader: exported('recently-added'),
  schema: z.object({ id: z.string(), order }),
});

const stats = defineCollection({
  loader: exported('stats', () => 'stats'),
  schema: z.object({
    resources: z.number(),
    domains: z.number(),
    sources: z.number(),
    verified_resources: z.number(),
    awaiting_verification: z.number(),
    unclassified_resources: z.number(),
    relationships: z.number(),
    verified_relationships: z.number(),
    by_domain: z.array(z.object({ id: z.string(), primary: z.number(), secondary: z.number() })),
  }),
});

const exportIndex = defineCollection({
  loader: file(`${EXPORTS}/index.json`, {
    parser: (text) => [{ ...(JSON.parse(text) as Row), id: 'index' }],
  }),
  schema: z.object({
    export_version: z.string(),
    schema_version: z.string(),
    taxonomy_version: z.string(),
    knowledge_revision: z.string(),
    upstream_revision: z.string(),
    files: z.array(z.object({ file: z.string(), count: z.number(), sha256: z.string() })),
  }),
});

export const collections = {
  resources,
  domains,
  threats,
  controls,
  components,
  patterns,
  frameworks,
  incidents,
  relationships,
  recentlyAdded,
  stats,
  exportIndex,
};
