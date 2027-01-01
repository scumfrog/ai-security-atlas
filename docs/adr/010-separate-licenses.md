# 010. Separate licenses for code and knowledge

## Context

Upstream is CC BY-SA 4.0, so what adapts it must keep that license. Creative Commons advises against its
licenses for software. The project is private and may become open source.

## Decision

- Knowledge, reports, exports and the pages that show them: CC BY-SA 4.0.
- The upstream copy in `third_party/`: unmodified, with its license.
- Framework catalogs: the terms of each publisher, recorded in each file. For the OWASP MCP Top 10
  (non-commercial) and ISO, only identifiers, titles or names.
- Code: all rights reserved until the owner chooses. Recommendation: Apache-2.0, for its patent grant and because
  it is easy to adopt.

## Alternatives

- **Everything under CC BY-SA 4.0.** One license, but a bad one for code.
- **MIT for the code now.** Nothing needs it while the repository is private, and it is hard to undo.

## Consequences

- Every export carries its license and attribution.
- Before publishing, somebody must review the terms of the OWASP MCP Top 10 again and choose the code license.
- This is an engineering decision, not legal advice.
