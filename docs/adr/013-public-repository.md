# 013. Public repository in a personal account

## Context

Readers of the published site had no way to report an error, because the repository was private. The owner
decided on 2027-01-01 to make it public and to move it from the `deangellabs` organization to the personal
account `scumfrog`. The content is a draft that no person has reviewed, and it should not carry the name of the
organization.

CI depended on reusable workflows in a private repository of the organization. A public repository cannot call
them.

## Decision

- The repository is `scumfrog/ai-security-atlas`, public, with its whole history. The site moves to
  <https://scumfrog.github.io/ai-security-atlas/>.
- Issues are the contact for corrections and removals. Vulnerabilities use the private reporting of GitHub.
- CI has no dependency outside this repository except pinned actions and two scanners checked by hash. It runs
  only on machines of GitHub, never on ours.
- `main` requires a pull request, signed commits, linear history and every CI job.
- A person merges the updates of Dependabot. The automatic merge belonged to the organization.
- The README carries the same draft notice as the site.

## Alternatives

- **Public in the organization.** It keeps the address and the rules, but puts its name on an unreviewed draft.
  It is the better home if this becomes a product or gets a team.
- **Private, with a contact address.** Nothing to migrate, but readers could not see where a record comes from.
- **A fork of Offensive AI Compilation.** The license does not ask for one. The structure and the history are
  different, and `upstream-mirror` already keeps the original history.

## Consequences

- Publishing the history cannot be undone: copies and forks survive.
- The old site address stops working. GitHub redirects the repository but not its Pages site.
- The GuardDog scan, which only gave warnings, and the change labels of the organization are gone.
- `noindex` does not cover the repository page. Search engines can index it and the files in it.
