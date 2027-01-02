# 014. Separate direct links from weaker ones

## Context

The review of the MCP and agent path found links that were useful but said too much:

- AML.T0099 was mapped to indirect prompt injection. The technique also covers poisoned data that is only false.
- AML.T0122 was mapped to server-side request forgery. The technique covers any exploit of a remote service.
  Because cases inherit threats through `maps-to`, two cases appeared to demonstrate a request forgery that
  neither of them describes.
- Privilege separation does not protect the channel between agents, but it limits what a forged message can do.

With only `maps-to` and `mitigated-by`, the choice was to overstate the link or to lose it.

## Decision

| Type | Use it when |
| --- | --- |
| `maps-to` | The framework entry and the threat are the same thing, or one contains the other as its main subject |
| `related-to` | The entry is broader or adjacent, and the threat is one of its scenarios |
| `enables` | The entry is a technique that can lead to the threat, but does not have to |
| `mitigated-by` | The control makes the threat less likely to succeed |
| `impact-limited-by` | The threat still succeeds, and the control reduces the damage |

- Cases inherit threats only through `maps-to`.
- The coverage of a pattern counts only `mitigated-by`.
- The site shows the weaker links in their own sections, with the reason next to each one.
- CWE enters as a framework with `partial` coverage: only the entries in use. CWE-918 is the direct reference for
  server-side request forgery.

## Alternatives

- **A strength field on each edge.** One type less to learn, but a consumer that ignores the field would read a
  weak link as a direct one.
- **Explain it in the statement of the edge.** The derivation of cases cannot read prose.

## Consequences

- The exports move to version 1.2. Consumers that filter by type see no new edges.
- Edges written before this decision were not checked against the new definitions. The review in issue #3 covers
  those of the MCP and agent path.
