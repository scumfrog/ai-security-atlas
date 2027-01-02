# Architecture

AI Security Atlas is a build, not a service. Python turns reviewed YAML into versioned JSON, and Astro turns
that JSON into a static site.

```text
 upstream Git repository              official framework catalogs
        | make snapshot                       | make/CLI, by hand
        v                                     v
 third_party/ (pinned) --make import--> knowledge/ <--- people, through pull requests
                                          |
                                          | validate: models, then references
                                          v
                                   compiled graph
                                          | make export
                                          v
                          public/exports/v1/*.json  (public contract)
                             |                         |
                             v                         v
                        Astro site                other consumers
                        + Pagefind index          (for example, Signal Radar)
```

## Parts

| Part | Responsibility |
| --- | --- |
| `pipelines/models.py` | The knowledge model. Generates `schemas/`. Checks the shape of every record. |
| `pipelines/importers/` | Reads the upstream Markdown through its syntax tree and the MITRE ATLAS release. |
| `pipelines/normalization/` | Canonical URLs, stable identifiers, and dates that a URL proves. |
| `pipelines/classification/` | Ordered rules from `knowledge/taxonomy/classification-rules.yaml`. |
| `pipelines/validation/` | References, duplicates, taxonomy, provenance and review rules. |
| `pipelines/reporting/` | Compiled graph, exports, schemas and Markdown reports. |
| `pipelines/enrichment/` | Contracts and validation gate for future proposals. Nothing calls it yet. |
| `apps/web/` | The site. Reads only the exports, through Astro Content Collections. |

## Knowledge model

Entities: resource, threat, control, component, pattern, framework and its requirements, incident,
vulnerability, source, and domain with its topics. Papers, tools, benchmarks, datasets and advisories are
resources with a `resource_type`, because they share every field.

Edges are typed and directed, and `RELATION_SIGNATURES` says which kinds each type can join:

| Edge | From | To |
| --- | --- | --- |
| `describes` | resource | threat, control, pattern, incident, vulnerability, component |
| `documents` | resource | framework |
| `evaluates` | resource | control, threat |
| `measures` | resource | topic |
| `supersedes` | resource | resource |
| `affects` | threat, vulnerability | component |
| `mitigated-by` | threat; requirement | control; requirement |
| `impact-limited-by`, `detected-by` | threat | control |
| `protects` | control | component |
| `implements`, `partially-implements`, `supports` | control | requirement |
| `maps-to` | threat | requirement |
| `related-to` | threat, control | requirement |
| `enables` | requirement | threat |
| `employs`, `demonstrates` | incident | requirement; threat |
| `composed-of`, `exposed-to`, `requires` | pattern | component; threat; control |

`maps-to` and `mitigated-by` are direct. `related-to`, `enables`, `impact-limited-by` and `detected-by` are weaker.
[ADR 014](../adr/014-strength-of-relationships.md) and [ADR 016](../adr/016-detection-and-single-threats.md) say when
to use each. [ADR 017](../adr/017-what-a-control-does-for-a-framework.md) grades what a control covers.

Each edge has its own provenance and review status. The compiled graph is `relationships.json`. It has the
shape of an edge table (`source`, `type`, `target` and attributes), so PostgreSQL or a graph database can
load it without a new model.

## Import

The importer compares three versions of each title and description: what it wrote last time
(`provenance.imported`), what upstream says now and what the record says. A local edit wins. Without one, the
upstream change enters. Records that upstream removes stay, marked with `present: false`.

Identifiers come from the canonical URL (arXiv number, DOI, or a readable part plus a hash), so a new title
does not change them.

## Site

- The explorer renders the whole list as HTML, so it can be read without JavaScript. With JavaScript it loads
  a small index and filters in the browser. Filters live in the address.
- Pagefind indexes the detail pages at build time for the full-text search.
- `SITE_URL` and `SITE_BASE` set the address. CI publishes `main` on GitHub Pages under `/ai-security-atlas/`
  ([ADR 012](../adr/012-publish-on-github-pages.md)).

## Future ingestion (designed, not active)

```text
 source config --> fetcher --> quarantine --> parser --> records `pending-review` --> pull request
 (in Git)          isolated    raw bytes,     no network,                             person
                   network     hashed         strict schema
```

- Each source is a versioned file with its endpoint, license, terms, rate limit and owner. No other source
  can be read.
- Candidate sources: MITRE ATLAS, OWASP, NIST and CISA releases, MCP and A2A documentation, arXiv metadata,
  CVE records, and the security blogs of Google, Microsoft, Anthropic and OpenAI.
- Only metadata and our own analysis are stored, never the full text of others.
- The fetcher needs every network protection in the [threat model](../security/threat-model.md).
- A schedule may open pull requests. It may never merge or publish.

## Signal Radar

The two projects stay independent. Signal Radar finds what is happening; the atlas keeps what is known.
Signal Radar can read the exports to recognize a known threat or resource. A finding that deserves to last
enters the atlas as a pull request with a `pending-review` record. That integration does not exist yet.
