# GitHub tracking adoption

## Scope and authority

On December 2, 2026 the owner authorized issue creation, a dedicated private
DesktopGizmo Project, a separate local context base, foundation commits and
push. This is not authorization for scheduled automation, Actions activation,
releases or application implementation.

| Setting | Adopted value |
|---|---|
| Repository | Public `Zanark/DesktopGizmo`, `R_kgDOWEOO4Q` |
| Project | Private [DesktopGizmo, number 17](https://github.com/users/Zanark/projects/17) |
| Content authority | Reviewed local numbered TODO workstreams |
| Stable identity | `dg-NN`, preserved across renames |
| Managed description | Eight fields, bounded by stable issue markers |
| Mapping | `scripts/todo-sync.json` and `TODO/github-sync-state.json` |
| Exclusions | Index 00 and perpetual ledger 07 |
| Invocation | Explicit preview/apply by an active authorized maintainer |
| Backlinks | Written to local workstream; commit/push only when authorized |
| Conflict policy | Stop affected item on unexpected remote edits; preserve human notes |
| Reverse sync | Not enabled; board moves do not rewrite local files |

The private Project contains public repository issues. Private Project visibility
does not make issue bodies private. All six initial workstreams are independently
public-safe. Never export session continuity, credentials or raw private logs.

## Runtime and provenance

`scripts/todo_sync.py` and its fixture suite were adapted from the owner's
existing `Zanark/SpriteCanvas` tracking implementation. The adapted boundaries
are DesktopGizmo stable IDs and private workspace guards. The repository
contains its own runtime/tests and has no sibling-project runtime dependency.

The synchronizer uses Python 3.9+ standard library and an installed authenticated
`gh` CLI. It inventories issues/items with pagination, previews by default,
locks apply writers, saves recovery intent atomically and reads back actual
issue, Project status and local backlink state. It is not a daemon.

## Commands on the current workstation

The credential helper is external local configuration, deliberately not copied
into the repository. It must remain available at this verified absolute path.
It supplies credentials to the trusted child only; never view or print its
ignored credential file, dump the environment or change shared authentication.

```powershell
python "C:\devdesk\homedesk\skill-library\skills\development-documentation-manual\scripts\with_github_token.py" -- gh api user --jq .login
python "C:\devdesk\homedesk\skill-library\skills\development-documentation-manual\scripts\with_github_token.py" -- python scripts\todo_sync.py --report .todo-sync\preview.json
python "C:\devdesk\homedesk\skill-library\skills\development-documentation-manual\scripts\with_github_token.py" -- python scripts\todo_sync.py --only dg-01 --apply --report .todo-sync\pilot.json
```

Require login `Zanark`. Preview all workstreams before a newly authorized batch;
omit `--only` only after reviewing the inclusion set. Repeat the same selection
to verify no-op recovery/idempotence. Reports belong only in ignored
`.todo-sync`; they are not public issue content.

On another machine, provision an approved credential source locally and verify
the account before invoking `python scripts\todo_sync.py`. Do not copy tokens or
machine-bound auth state. The synchronizer itself is portable; the workstation
credential helper path is not a clean-machine installation guarantee.

## Status mapping and recovery

NOT_STARTED/DEFERRED -> open/Backlog; READY -> open/Ready; IN_PROGRESS ->
open/In progress; IN_REVIEW -> open/In review; DONE -> closed/completed/Done.
CANCELLED/SUPERSEDED -> closed/not planned/Backlog. BLOCKED stays open and needs
explicit blocker and agreed stage metadata. Status option IDs are discovered
and verified, not inferred from spelling.

Unexpected title/managed-body/lifecycle/board changes are conflicts even in this
one-way mode. Human notes outside managed markers are retained. Do not repair
conflicts by deleting issues or clearing the saved baseline.

If a mutation times out, retain its intent and rerun discovery before deciding
what happened. Issue creation, Project membership and backlink writes are not
one transaction. Uncertain creations are not automatically replayed. A stale
writer lock needs inspection of its exact PID/ownership; never kill by process
name or blindly remove recovery files.

## Qualification boundary

Offline fixtures test the synchronizer's behavior; authorized live pilot and
zero-write reruns establish this repository's actual integration. Results are
recorded in [dg-01](../../TODO/01_PROJECT_FOUNDATION.todo) and the
[ledger](../../TODO/07_DEVELOPMENT_LEDGER.todo). No unattended or two-way
synchronization is claimed.

Initial adoption on December 2 created six issues and six issue-backed Project
items. Pilot and full repeats reused the same mappings without new items.
After foundation publication at `9fe8035`, dg-01 was closed/completed and moved
to Done; dg-02 through dg-06 remain open/Backlog. These are tracking states,
not evidence that the planned application tools exist.
