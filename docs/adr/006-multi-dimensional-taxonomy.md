# 006. Multi-dimensional taxonomy

## Context

Upstream files each entry under one heading, and its two main branches are "abuse" and "use". A paper on
authorization between MCP agents belongs to protocols, identity and agents at once.

## Decision

- 15 domains and 147 topics in `knowledge/taxonomy/taxonomy.yaml`, with their own version.
- A resource has one primary domain, any number of secondary ones, topics and free tags.
- Ordered rules assign them from the upstream heading and the words of the entry. Each record names the rules
  that matched.
- What matches no rule stays unclassified and visible. It is never dropped or forced.
- The site reads the taxonomy as data and has no domain in its code.

## Alternatives

- **Only tags.** Flexible, but nobody can see what is missing.
- **A language model.** Probably better on unusual titles, but not reproducible, and the first version must not
  depend on a provider.

## Consequences

- Coverage is measurable, and it shows real gaps: identity, data and runtime are almost empty.
- Rules read titles and short descriptions, so they make mistakes. People correct them with `method: manual`.
- Renaming a domain breaks addresses and consumers, so it is a major version.
