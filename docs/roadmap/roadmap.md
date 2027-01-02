# Roadmap

State on 2027-01-02.

| Phase | State |
| --- | --- |
| 0. Assessment and bootstrap | Done |
| 1. Knowledge foundations | Done |
| 2. Upstream migration | Done |
| 3. Web application | Done |
| 4. Quality and security | Done |
| 5. Exports, upstream sync, enrichment contracts | Done. Ingestion is designed but not built |

## Next: from knowledge base to knowledge graph

The value now depends on reviewed links, not on more code. In this order:

1. **Review the MCP and agent path.** Check the threats, controls and mappings behind the "MCP integration"
   pattern with a person, and mark them as reviewed. It is small and covers the most requested question.
   On 2027-01-02 the owner approved part 1 of issue #3, seven statements of part 2, three threats of
   part 3 and eight controls of part 4: 21 links are reviewed. What changed after the comments waits for approval,
   and part 5 is open.
2. **Fill the empty domains.** Identity, data and context, runtime, protocols and supply chain have almost no
   resources, because upstream does not cover them. Add primary sources by hand: the MCP and A2A
   specifications, OAuth guidance for agents, NIST and CISA publications.
3. **Resolve the 51 unclassified resources and the 5 links with conflicting titles.**
4. **Add vulnerabilities.** The schema exists and has no records. Start with CVEs in MCP servers and agent
   frameworks.
5. **Link checker**, with the network protections of the threat model.
6. **Signal Radar reads the exports**, and proposes records through pull requests.

## Decisions for the owner

- When to remove the draft notice and `noindex`. Both wait for a person to review the curated content.

## Known limits

- No resource is verified, and 332 of 597 records have no evidence level, because upstream does not give one.
- 432 resources have no publication date. Dates come only from arXiv or IACR numbers and from addresses that
  contain them.
- Authors, organizations, licenses and technical maturity of the resources are mostly unknown.
- The explorer sends the whole list as HTML. It works well with 600 records; above some 3,000 it will need
  pages.
- Filters accept one value per field.
- `minimatch` has a moderate advisory (GHSA-p9q2-3w37-w9wr). It only runs in the linter, and the fixed version
  was younger than the 7-day cooldown.

## Gaps found by the review before publishing (2027-01-01)

- No threat covers overreliance on wrong answers (LLM09), human-agent trust exploitation (ASI09) or rogue agents
  (ASI10). Proposed identifiers for the last two: `human-agent-trust-exploitation` and `rogue-agent-behavior`. ASI09
  goes first, because an agent can manipulate the person who has to approve its actions.
- The edges outside the MCP and agent path were not checked against the definitions of ADR 014 and ADR 016.
- Identity abuse and cascading failure have no documented case. Read the cases to find one that shows the event and
  not only an earlier step. Candidates: AML.CS0024 for cascading failure, and AML.CS0054 for tool poisoning, tool
  misuse and disclosure. Excessive agency maps to no ATLAS technique, so its cases have to be linked by hand.
- `demonstrates` does not tell an attempt from an attack that worked. AML.CS0047 is an attempt.
- Controls that the owner proposed for a next iteration: `delegation-boundaries` and `scope-drift-detection` first, then
  `approval-binding`, `telemetry-protection` and `memory-recovery`.
- The threats mix weaknesses, techniques, events and impacts. Telling them apart would describe attack chains (ADR 016).
- NIST published a draft of version 2.0 of its AI risk framework on 2026-12-09. The catalog still uses version 1.0,
  the final one.
