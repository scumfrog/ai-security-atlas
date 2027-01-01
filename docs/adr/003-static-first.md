# 003. Static first

## Context

The atlas is read much more than it is written. Changes go through review, so they arrive a few times a week at
most. There is no user data.

## Decision

Build a static site with Astro. Filter in the browser and search with Pagefind, which builds its index with the
site. No server, database, queue or login.

## Alternatives

- **Next.js or another server framework.** Useful for personal or live data, which we do not have. It adds a
  process to run and patch.
- **A search service such as Meilisearch or Algolia.** Better ranking, but another system, and a third party
  would receive the queries.

## Consequences

- It costs almost nothing to run, and there is almost nothing to attack.
- Every change needs a build, which takes seconds.
- The explorer loads the whole list. Above some 3,000 records it will need pages or a split index.
