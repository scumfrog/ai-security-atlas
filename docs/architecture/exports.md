# Export contracts

`make export` writes the files to `apps/web/public/exports/v1/`. The built site serves them at
`/exports/v1/`.

## Envelope

Every file is a JSON object with `export`, `export_version` and `items`, plus the versions of the schema and
the taxonomy, the licenses and the attribution. Read `index.json` first: it lists each file with its item count and SHA-256.

`knowledge_revision` is a hash of the content. It changes only when the knowledge changes, so a consumer can
use it to skip work. Files carry no build time.

## Files

| File | Items |
| --- | --- |
| `resources.json` | Every resource, with its source and the identifiers of related entities |
| `taxonomy.json` | Domains and topics |
| `threats.json`, `controls.json`, `components.json`, `patterns.json` | Curated entities |
| `frameworks.json` | Framework catalogs with their versioned requirements |
| `framework-mappings.json` | Edges between our entities and framework requirements. Only `maps-to` is a direct match of a threat |
| `incidents.json`, `vulnerabilities.json` | Documented cases; vulnerabilities is empty for now |
| `relationships.json` | The whole graph as a list of edges |
| `sources.json` | Publishers |
| `recently-added.json`, `recently-updated.json` | Up to 50 resources each, in short form |
| `stats.json` | One item with the figures that the site shows |

## Rules for consumers

- References look like `threat:tool-poisoning` or `requirement:mitre-atlas/AML.T0051`.
- Read `review_status` and `origin` before you trust a record or an edge. `pending-review` is a proposal.
- `null` means unknown. It never means "none" or "not applicable".
- `similar_resources` is a navigation aid computed from shared topics. It is not a relationship.
- Text fields are plain text from third parties. Escape them.
- Keep the `attribution` object of the envelope: the content is CC BY-SA 4.0, except the third parties it lists.
- Do not link to a resource whose `lifecycle_status` is `unavailable`: the address may belong to somebody else now.
- Rejected records and relationships are not exported.

## Versions

- `export_version` is `major.minor`. A new file or field raises the minor number. Removing, renaming or
  changing the meaning of one raises the major number and moves the files to `/exports/v2/`.
- `schema_version` follows the resource records in `knowledge/resources/`.
- `taxonomy_version` follows semantic versioning. Removing or renaming a domain or topic is a major change.

Version 1.1 added `attribution` to every file and `lifecycle_status` to the recent lists.

Version 1.2 added the edge types `related-to`, `enables` and `impact-limited-by`, the framework coverage
`partial` and the requirement kind `weakness`. In an `enables` edge, the framework requirement is the source.
Ignore the edge types that you do not know.

Version 1.3 added `guidance` to the patterns: each recommendation with its normative level, scope, source and review
status ([ADR 015](../adr/015-normative-levels.md)). Do not turn a `should` or a `design-guidance` into a requirement.

Version 1.4 added the edge type `detected-by` ([ADR 016](../adr/016-detection-and-single-threats.md)). Do not count it
as prevention. The threat `excessive-agency` no longer covers the misuse of tools, which is now `tool-misuse`. It also
added `partially-implements` and `supports` from a control to a requirement, and the requirement kind `subcategory`
([ADR 017](../adr/017-what-a-control-does-for-a-framework.md)). Count only `implements` as coverage.

The public address is <https://scumfrog.github.io/ai-security-atlas/exports/v1/index.json>. RSS and Atom feeds
do not exist yet.
