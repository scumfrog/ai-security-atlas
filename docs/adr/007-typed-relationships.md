# 007. Typed relationships without a graph database

[ADR 014](014-strength-of-relationships.md) adds types that separate direct links from weaker ones.

## Context

The aim is a security knowledge graph: start at a risk and reach the research, the affected components, the
controls, the tools and the framework requirements. Some links are official, others are only proposals.

## Decision

- Edges are records with type, source, target, provenance and review status.
- A table of signatures says which kinds each type can join. Validation rejects the rest and any edge to
  something that does not exist.
- Edges from official catalogs count as verified at the version of the catalog. Edges from rules or from an AI
  assistant are always `pending-review`. The site shows the difference.
- The build compiles them into `relationships.json`, with the columns of an edge table.

## Alternatives

- **Neo4j or another graph database.** Useful for deep queries over a large graph. With 2,400 edges, an index
  in memory is enough.
- **RDF and SPARQL.** Good interoperability, but hard to edit and review by hand.
- **Lists of identifiers inside each record.** Simple, but a link could not have its own provenance.

## Consequences

- The graph can move to PostgreSQL or a graph database by loading one file.
- Reviewing one edge of a group means splitting the group. It is a small cost and keeps the files short.
