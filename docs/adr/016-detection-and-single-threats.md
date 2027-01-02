# 016. Separate detection from mitigation, and threats from the steps around them

## Context

The review of the threats of the MCP and agent path found two habits that overstated what the atlas knows:

- `runtime-telemetry` reduced seven threats. A log reveals an attack, but stops nothing without a response. Any
  measure of preventive coverage counted it.
- Some threats included the technique that comes before them or the damage that comes after. Credential harvesting
  was mapped to identity abuse, and prompt propagation to cascading failure. "Excessive agency and tool misuse" was
  one record, although an agent can misuse a tool with exactly the permissions it needs.

## Decision

- New edge type `detected-by`, from a threat to a control: the control reveals the threat, and something else has to
  respond.
- A control can have different links to different threats. Its `function` says what it mainly does.
- A threat describes one event. A technique that leads to it is `enables`. A later or broader event is `related-to`.
  A control that acts once the event has happened is `impact-limited-by`.
- `excessive-agency` keeps its identifier and covers excess authority. `tool-misuse` is a new threat.

## Alternatives

- **Use the `function` of the control to tell detection apart.** It works until one control prevents a threat and
  detects another.
- **Classify every threat as weakness, technique, event or impact.** It would describe attack chains better. It needs
  a judgement on each of the 31 threats, so it waits for its own review.

## Consequences

- The exports move to version 1.4.
- Cases follow only `maps-to`, so some threats lose cases that showed an earlier step. Identity abuse and cascading
  failure had none left on the day of the decision. That is a gap to fill by reading the cases, not by loosening the mapping.
- `abuse-monitoring`, `synthetic-media-detection` and `adversarial-testing` are outside the reviewed path and still
  use `mitigated-by`.
