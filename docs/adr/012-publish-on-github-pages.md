# 012. Publish the site on GitHub Pages

ADR 013 changed the address and made the repository public. The rest still applies.

## Context

The owner asked on 2027-01-01 to make the site public after a review of its content, licenses, links, data and
indexing. The repository stays private. The organization has the Team plan, which allows a public Pages site
from a private repository but cannot restrict who reads it.

The review corrected what it found: mappings that said more than the official texts, missing MCP risks, dead
links and one that led to sexual deepfake tools, and license texts that were not served. The curated content
still has no human review.

## Decision

- Publish at <https://deangellabs.github.io/ai-security-atlas/> from `main`, in the `CI` workflow, and only
  after every other job passes.
- The job that publishes has `pages: write` and `id-token: write`, and runs no code from this repository. The
  build runs in another job, with read permission.
- Every page carries a draft notice and `noindex, nofollow`. Both stay until a person has reviewed the curated
  content. Removing either is a decision of the owner.
- Rejected records and relationships stay in Git, with the reason, and out of the exports and the site.
- Resources marked `unavailable` are shown without a link.
- Each export file carries its full attribution, because readers cannot open the repository.

## Alternatives

- **Vercel or Cloudflare Pages.** They send custom headers, which Pages cannot. They add a provider and a
  credential, and the site has no login or user data to protect.
- **Wait for the human review.** Safer for the reader, but it delays any feedback. The notice states the limit.
- **Private access.** It needs the Enterprise Cloud plan or another host.

## Consequences

- Anyone can read and copy the site and the JSON files. Unpublishing does not recall the copies.
- Every merge to `main` publishes, including an automatic merge of a dependency update.
- `robots.txt` has no effect under a subpath, because crawlers read only the one at the root of the host. The
  `noindex` tag does the work on pages; the JSON files have no equivalent.
- To unpublish: delete the Pages site in the repository settings, and remove the `pages` and `deploy` jobs.
