# Threat model of the platform

Scope: the pipelines, the repository, its CI and the static site. Reviewed on 2027-01-01 against the code. It
was reviewed again that day for the first publication, and needs another review before any automatic ingestion.

## Assets

| Asset | Why it matters |
| --- | --- |
| Integrity of the knowledge | People make security decisions with it |
| Provenance and attribution | Trust and license compliance depend on them |
| Repository and CI | A way to change everything else |
| Readers' browsers | They open pages built from third-party text |
| Privacy of the repository | Only the built site is public |
| Reputation of the publisher | The site carries the name of the organization |

## Trust boundaries

1. **Upstream repository to pinned snapshot.** Anyone who gets a pull request merged upstream writes text
   that we import.
2. **Snapshot and YAML to the pipelines.** Untrusted text becomes records.
3. **Exports to HTML.** Third-party text reaches a browser.
4. **Site to linked pages.** We do not control what is there.
5. **Pull request to CI.** Code that nobody has reviewed runs on a runner.
6. **Dependencies to the build.** Third-party code runs on our machines.
7. **Model answers to records (future).** Generated text asks to become knowledge.

## Threats and mitigations

| # | Threat | Boundary | Mitigation in place |
| --- | --- | --- | --- |
| 1 | Upstream adds a malicious or misleading link | 1 | The revision and the hash of the snapshot are pinned. Changes arrive as a diff to review. Every record starts as `imported`, never as verified |
| 2 | Script injection through a title, description or URL | 2, 3 | Only http and https URLs, without credentials. Astro escapes all text; the linter forbids `set:html` and `innerHTML`. The CSP allows only our own scripts |
| 3 | Invisible or reversed characters disguise text | 2 | Zero-width, bidirectional and control characters fail validation |
| 4 | A YAML file runs code or exhausts memory | 2 | Safe loader, no aliases, no duplicate keys, a size limit per file |
| 5 | Slow regular expressions (ReDoS) | 2 | Rules are plain words, never patterns. No expression is built from data |
| 6 | An invented mapping looks official | 2, 7 | Identifiers must exist in a versioned catalog. Machine origins cannot be marked as reviewed. The site labels them |
| 7 | Instructions hidden in imported text control an assistant | 1, 7 | No model runs in the pipelines. AGENTS.md says imported text is data. The gate accepts only known identifiers in a strict schema |
| 8 | A linked page attacks the reader | 4 | Links show their host and use `noopener noreferrer`. The site loads nothing from other hosts |
| 9 | A pull request steals credentials | 5 | Our jobs have read-only permission, no secrets, and do not keep the token. The jobs that publish do not run for pull requests. A person must approve each workflow run of an outside contributor, and no run reaches our machines |
| 10 | A compromised action or package | 5, 6 | Actions pinned by commit, lockfiles with hashes, 7-day cooldown, install scripts off except esbuild, known-malware and vulnerability checks |
| 11 | A secret enters the repository | 5 | gitleaks in pre-commit and CI |
| 12 | Something private is published in a commit, an issue or a CI log | all | The repository is public, so everything in it counts as published. gitleaks reads the whole history, and GitHub blocks pushes with known secrets |
| 13 | A search query injects markup | 3 | Queries and results are written as text. A browser test covers it |
| 14 | Somebody publishes a modified site | 5, 6 | Only `main` publishes, after every check. The job with write access runs no code from the repository, and the `github-pages` environment accepts only `main` |
| 15 | A linked address changes owner | 4 | Links were reviewed by hand on 2027-01-01. Dead ones are shown without a link and harmful ones are rejected |
| 16 | Readers or search engines take the draft as reviewed advice | 3 | Draft notice and `noindex` on every page, both covered by tests, and a status on every link |

## Requirements for future network access

`git fetch` of the one configured repository is the only network access of the pipelines. Anything that
fetches other addresses, link checks included, must have all of these first:

- Destinations from a list in Git. Only https, with the certificate verified.
- DNS resolved once, the address checked, and the connection made to that address (DNS rebinding).
- Private, loopback, link-local and cloud metadata ranges blocked, in IPv4 and IPv6.
- At most three redirects, each checked again from the start.
- Limits on size (also after decompression), time, content type and requests per host.
- A process without credentials or write access to the repository. Its output is data to validate.

## Requirements for future model enrichment

- The provider gets one request and returns text. It has no tools, files, credentials or network of its own.
- Only the public title and description of a resource leave the repository, and only after the owner
  configures a provider. Notes and review history never leave.
- The answer goes through `pipelines/enrichment/gate.py` and then to a person.

## Remaining risks

- **Nobody has reviewed the curated content.** An AI assistant drafted the threats, controls, patterns and
  most links. The labels say so, but a reader can ignore them. This is the largest risk today.
- **Links can rot or change owner.** The review of 2027-01-01 found two that had. There is no automatic check yet.
- **The CSP is in a `<meta>` tag**, which cannot carry `frame-ancestors`. GitHub Pages cannot send
  that header or `X-Content-Type-Options`. Another site can embed ours, but there is no login, form or user data to
  steal. Accepted in ADR 012.
- **The JSON files can be indexed.** They cannot carry `noindex`, and `robots.txt` has no effect under a subpath.
- **Pagefind needs `wasm-unsafe-eval`.** It allows WebAssembly but not `eval`.
- **One person maintains the repository.** That person can merge their own changes, so the checks are the only
  second look.
- **Anyone can open issues and pull requests.** Their text is untrusted data, also for an assistant that reads it.
- **Exports are not signed.** The hashes in `index.json` detect accidents, not an attacker who can change both.
