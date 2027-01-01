import type { Item } from './explorer';
import type { Resource } from './atlas';

/** The part of a resource that the explorer needs in the browser. */
export const toItem = (r: Resource): Item => ({
  id: r.id,
  title: r.title,
  text: [r.description, r.source_name, ...r.tags, ...r.authors].filter(Boolean).join(' '),
  domain: [r.primary_category, ...r.secondary_categories].filter((d): d is string => d !== null),
  type: r.resource_type,
  year: r.publication_date?.slice(0, 4) ?? null,
  source: r.source,
  tag: r.tags,
  review: r.review_status,
  lifecycle: r.lifecycle_status,
  framework: r.frameworks,
  maturity: r.technical_maturity,
  evidence: r.evidence,
  published: r.publication_date,
  added: r.date_added,
  verified: r.last_verified,
});
