# 004. Git is the source of truth

## Context

Knowledge needs history, review and a way to go back. Few people edit it.

## Decision

Records are YAML files in Git. A pull request is the review. Compiled data (exports and search index) is
generated and stays out of Git; reports and schemas are committed because their diff helps the review.

## Alternatives

- **PostgreSQL.** Strong queries and constraints, but review, history and backups would have to be built.
- **A headless CMS.** Comfortable for editors, but it moves the truth to another system with its own accounts.

## Consequences

- Everything works offline and can be reproduced from a commit.
- Referential integrity is our job: `make validate` does it, and the build fails without it.
- Many people editing at once would be uncomfortable. If that happens, a database can load the exports.
