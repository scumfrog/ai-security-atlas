# 010. Separate licenses for code and knowledge

## Context

Upstream is CC BY-SA 4.0, so what adapts it must keep that license. Creative Commons advises against its
licenses for software. The project is private and may become open source.

## Decision

- Knowledge, reports, exports and the pages that show them: CC BY-SA 4.0.
- The upstream copy in `third_party/`: unmodified, with its license.
- Framework catalogs: the terms of each publisher, recorded in each file. For the OWASP MCP Top 10
  (non-commercial) and ISO, only identifiers, titles or names.
- Code: Apache-2.0, chosen by the owner on 2027-01-01. It grants patent rights and is easy to adopt. `LICENSE`
  has its text and `NOTICE` says what it covers.

## Alternatives

- **Everything under CC BY-SA 4.0.** One license, but a bad one for code.
- **MIT for the code.** Shorter, but without a patent grant.
- **All rights reserved while the repository is private.** It would delay the decision without any benefit.

## Consequences

- Every export carries its license and attribution.
- OWASP publishes two licenses for the MCP Top 10: CC BY-NC-SA 4.0 on its page and CC BY-SA 4.0 in `LICENSE.md`. We
  assume the stricter one, and our license excludes its titles (checked on 2027-01-01).
- This is an engineering decision, not legal advice.
