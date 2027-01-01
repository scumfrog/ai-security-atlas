# 011. Security boundaries for untrusted content

## Context

The atlas consists of text and links written by strangers, many about attack techniques. That text goes through
our pipelines, our CI and the readers' browsers, and AI assistants read it while they work here.

## Decision

- Imported text is data at every step. Nothing executes it, renders it as HTML or follows it as an instruction.
- Strict checks at the entrance: URL protocols, forbidden characters, lengths, safe YAML.
- Escaping at the exit, plus a CSP without inline code as a second barrier.
- The pipelines do not open the links they import. The only network access is `git fetch` of one configured
  repository, in commands that CI does not run.
- CI jobs have read permission and no secrets, and deploy nothing.
- Referenced tools, exploits and models are never downloaded.

The [threat model](../security/threat-model.md) has the details and the conditions for future network access.

## Alternatives

- **Sanitize HTML and allow part of it.** We need no markup from third parties, so escaping everything is simpler
  and safer.
- **Check the links during the build.** It would open hundreds of unknown addresses from CI and make builds
  depend on them.

## Consequences

- Dead links are not detected yet.
- Descriptions lose the formatting they had upstream.
