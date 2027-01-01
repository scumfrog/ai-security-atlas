# Contributing

To report an error or suggest a resource,
[open an issue](https://github.com/scumfrog/ai-security-atlas/issues/new/choose). To change something yourself,
open a pull request. Code enters under Apache-2.0 and knowledge under CC BY-SA 4.0, as [NOTICE](NOTICE) explains.
Say so if you wrote or sell what you propose.

## Add or correct a resource

1. Create or open the file in `knowledge/resources/`. The name is the record identifier. Copy a similar
   record; `schemas/resource.schema.json` lists the fields.
2. Use `provenance.origin: editorial` for a record you write yourself.
3. Leave as `null` what you do not know, above all dates and authors.
4. Add an event to `review_history` with your handle and what you changed.
5. Run `make validate`, then `make dev` to see the page.

Write your own summary. Do not copy an abstract or an article.

## Review what a machine proposed

Threats, controls, patterns and most links were drafted by an AI assistant or by rules, and they say so.
To approve one:

1. Read the sources and check the claim and any framework identifier.
2. Change `origin` to `editorial`, set `review_status` to `reviewed` or `verified`, and write in `statement`
   who checked it and against what.
3. To approve one link of a group in `knowledge/relationships/`, move it to its own group.

Delete wrong links, or mark them `rejected` if somebody may propose them again.

## Classify a pending resource

Filter by "Unclassified" in the resource explorer, or read `reports/migration-report.md`. If a general rule
would have matched, add it to `knowledge/taxonomy/classification-rules.yaml` and run `make import`. If not,
set the category in the record with `classification.method: manual`.

## Take changes from upstream

1. `make sync` writes `reports/upstream-sync.md` and changes nothing else.
2. On a branch, run `make snapshot` and `make import`.
3. Review the diff. Your edits stay; removed references remain in the atlas, marked as no longer present.
4. Open a pull request.

## Change code

Read [AGENTS.md](AGENTS.md), add a test and run `make check`.
