# AI Security Atlas

A structured knowledge base about the security of AI systems. It connects research and documented
cases with threats, affected components, controls, evaluation tools and framework requirements, and it
says where every record and every link comes from.

It starts from [Offensive AI Compilation](https://github.com/jiep/offensive-ai-compilation), imported
at a pinned revision. The site is <https://scumfrog.github.io/ai-security-atlas/>.

> **Draft.** An AI assistant wrote the threats, controls, patterns and most links between them. A person has
> approved only what is marked as reviewed. Every record states its origin and review status. To report an error,
> [open an issue](https://github.com/scumfrog/ai-security-atlas/issues/new/choose).

## Start

You need [uv](https://docs.astral.sh/uv/) 0.11 or later and [pnpm](https://pnpm.io/) 11. They install the
pinned Python and Node.js versions. macOS and Linux work.

```bash
make install    # dependencies and the test browser
make dev        # http://localhost:4321
```

| Command | What it does |
| --- | --- |
| `make dev` | Development server. Full-text search needs the built site. |
| `make build`, `make preview` | Build the static site; serve that build. |
| `make validate` | Check schemas, identifiers, taxonomy and references. |
| `make import` | Import the pinned upstream snapshot and write the migration report. |
| `make export` | Write the JSON exports that feed the site. |
| `make sync` | Report what changed upstream without applying it. |
| `make test`, `make e2e` | Unit and integration tests; browser and accessibility tests. |
| `make check` | Everything CI checks, except the dependency audit. |

`make` lists the rest.

## How it works

```text
third_party/ (pinned upstream snapshot)
      |  make import
      v
knowledge/ (YAML records, edited by people)  --->  schemas/ (JSON Schema)
      |  make export: validate, then compile the graph
      v
apps/web/public/exports/v1/ (versioned JSON)  --->  apps/web (Astro static site)
```

The site and any other consumer read only the exports. There is no database and no server.

## Read next

- [Architecture](docs/architecture/overview.md) and [export contracts](docs/architecture/exports.md)
- [Threat model](docs/security/threat-model.md)
- [Roadmap and known limits](docs/roadmap/roadmap.md)
- [Migration report](reports/migration-report.md)
- [Decisions](docs/adr/)
- [How to contribute](CONTRIBUTING.md)

## Licenses

The code is under [Apache-2.0](LICENSE). The knowledge base is under [CC BY-SA 4.0](knowledge/LICENSE) because it
adapts upstream material. [NOTICE](NOTICE) says what each one covers, and
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) has the attribution.
