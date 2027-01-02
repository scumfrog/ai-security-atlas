# 017. Say how much of a framework entry a control covers

## Context

Every link from a control to a framework entry was `implements`. The review of the controls showed that most of them
cover only a part: an allowlist of MCP servers does not implement GOVERN-6 of NIST, which is about all third-party
risk. Anyone who counts these links to measure compliance would get a figure that is too high.

## Decision

| Type | Meaning |
| --- | --- |
| `implements` | The control does what the entry asks, at the level of detail of the entry |
| `partially-implements` | The control covers an identifiable part of the entry |
| `supports` | The control helps to meet the entry or gives evidence for it, and does not meet it |
| `related-to` | The entry is about something close. Nothing is said about coverage |

- A control cannot `implements` a whole category. Validation rejects it.
- The NIST AI RMF catalog gains the subcategories that a control refers to, such as GOVERN-1.6 for the inventory of AI
  systems. Their labels are ours, and the identifiers are official.
- `implements` says what the control is designed to do. Only an assessment of a real system can say that a requirement
  is met.

## Alternatives

- **A percentage.** It looks exact, and nobody could defend the number.
- **Add the 72 subcategories now.** Most would have no link. They can enter when something refers to them.

## Consequences

- The exports move to version 1.4. A consumer that reads only `implements` sees fewer links, and all of them are
  stronger.
- The controls outside the MCP and agent path keep `implements` for the mitigations of ATLAS until someone reviews them.
- `execution-limits` is a new control. `circuit-breakers` keeps its identifier, and is now only about stopping calls to
  something that fails.
