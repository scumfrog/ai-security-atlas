# 009. People approve every enrichment

## Context

Language models can propose categories and links much faster than people. They also invent, and the text they
would read comes from strangers.

## Decision

- No model runs in the pipelines. `pipelines/enrichment/` has only the contracts and the gate.
- A provider receives the public title and description, and the identifiers it may use. It returns JSON.
- The gate accepts only the exact schema and known identifiers. The result is `ai-generated` and
  `pending-review`.
- Validation forbids marking machine origins as reviewed. To approve, a person takes authorship: they change the
  origin to `editorial`.
- The first threats, controls, patterns and mappings were drafted by an AI assistant during development. They
  follow the same rule. All started as pending.

## Alternatives

- **Publish above a confidence threshold.** The confidence of a model is not evidence.
- **No AI content at all.** Safer, but the graph would have started empty.

## Consequences

- The atlas starts with much unreviewed content, and says so on each page.
- Human review is the bottleneck, on purpose.
