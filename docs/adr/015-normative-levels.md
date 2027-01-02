# 015. Say how strong each recommendation is and where it applies

## Context

The patterns listed their recommendations as plain sentences. The review of the MCP and multi-agent patterns found
that this hid three differences:

- "Local servers check `Origin` and listen on localhost" joined a MUST that covers every HTTP server with a SHOULD
  that covers only local ones.
- "HTTPS only, no private addresses" is a SHOULD with exceptions, and would forbid an internal authorization server.
- "All connected servers share one context" described one design of the host as a property of the protocol.

If requirements or guardrails are ever generated from the atlas, a contextual recommendation would become a
universal rule.

## Decision

Each recommendation of a pattern is an object with:

| Field | Meaning |
| --- | --- |
| `text` | One recommendation. A MUST and a SHOULD go in separate entries |
| `level` | `must`, `should` or `may`, as the cited source says it, or `design-guidance` |
| `applies_to` | Who or what it covers, such as "MCP clients in production" |
| `review_status`, `provenance` | Its own review and sources. Without them, those of the pattern |

- `must`, `should` and `may` need a source and `applies_to`. Validation rejects them otherwise.
- A source that recommends something without one of those words gives `design-guidance`.
- `must` is the strongest level of the source, not of this atlas.

## Alternatives

- **Write the level in the sentence.** Simple, but nothing can filter or check it.
- **The same fields in threats, controls and assumptions.** Those texts describe and do not prescribe. The change can
  grow to controls when somebody needs it.

## Consequences

- A person can approve one recommendation without approving the whole pattern.
- The exports move to version 1.3. `considerations` is still a list of texts, and the new field `guidance` has the
  detail.
- `schema_version` stays at 1.0: it belongs to the resource records, and they do not change.
