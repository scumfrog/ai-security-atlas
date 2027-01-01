# 005. Structured records with one strict model

## Context

Upstream is one Markdown document. Its tables cannot say who reviewed an entry, how strong its evidence is or
what it relates to.

## Decision

- One YAML file per resource, and one file per collection for the small curated entities.
- Pydantic models in `pipelines/models.py` define everything and generate the JSON Schemas.
- Unknown fields are errors. Unknown values are `null`.
- Papers, tools, benchmarks and datasets share the resource model and differ in `resource_type`.
- Identifiers come from the canonical URL and never from the title.

## Alternatives

- **Markdown with front matter.** Good for long text. Our records are mostly fields.
- **JSON.** Stricter, but harder to edit and review by hand.
- **JSON Schema as the origin.** It cannot express rules between fields, so validation would live in two places.

## Consequences

- 597 small files. Diffs are clear and conflicts are rare.
- A change of model is a change of `schema_version` and may need a migration of the files.
