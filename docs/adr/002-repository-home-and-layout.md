# 002. Repository home, language and layout

## Context

The specification asks for a new private repository called `ai-security-atlas`, with the upstream history, and
proposes a folder layout. The owner had already created the private and empty `deangellabs/ai-atlas` from the
organization template. Its `main` branch requires linear history, signed commits and the organization checks.

## Decision

- Work in `deangellabs/ai-atlas`. The product is called AI Security Atlas.
- Keep the upstream history in the branch `upstream-mirror`, at the pinned revision, and never merge it.
  `upstream` is a remote that can only fetch.
- Keep an unmodified copy of the upstream document in `third_party/`, so a clone can rebuild everything offline.
- Write everything in English, as the specification asks. The organization default is Spanish.
- Adapt the layout: decisions stay in `docs/adr/` (organization rule); tools and benchmarks are resources with
  a type, not folders; browser tests live in `apps/web/e2e`. There are no empty folders.

## Alternatives

- **A second repository called `ai-security-atlas`.** It matches the text but leaves two repositories for one
  project. Renaming this one later takes one command, and GitHub redirects the old address.
- **Merge the upstream history into `main`.** It breaks the linear history and signature rules, and mixes
  website commits with ours.

## Consequences

- The inherited workflows exist only in the mirror branch. The one that deploys runs on `main`, so it never runs
  here.
- `git log upstream-mirror` gives the attribution of each line.
