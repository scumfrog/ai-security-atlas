# 008. Upstream is a source, not an authority

## Context

Upstream stays active. We want its new entries without losing local corrections, and without letting it change
our structure.

## Decision

- The importer reads only a pinned snapshot, whose hash is checked. It never reads the network.
- `make sync` fetches the latest revision, compares it with the manifest and writes a report. It changes nothing
  else.
- `make snapshot` moves the pin. `make import` applies it with a three-way merge, in which local edits win.
- Resources that upstream removes stay, marked as not present.
- A person reviews the diff in a pull request.

## Alternatives

- **Merge the upstream branch.** It would bring its website and workflows, and conflicts on each change.
- **Import once and forget.** Simple, but it loses future contributions.
- **A scheduled job that opens pull requests.** Reasonable later. The first milestone excludes automatic ingestion.

## Consequences

- The same snapshot always gives the same files. CI checks it on each change.
- If upstream changes the link of an entry, the atlas sees one removal and one addition. A person has to join
  them.
