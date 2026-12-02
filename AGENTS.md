# DesktopGizmo contributor contract

## Product boundary

DesktopGizmo is an OS-aware hub of tools for interacting with the user's machine.
Windows is the first target. Tool availability depends on the current OS and
actual prerequisites. Other OS support is future work, not a shipped capability.
The framework, Windows version floor, first tools and distribution model are
undecided. Do not select or implement them until the owner supplies the next brief.

## Start here

Read `README.md`, `TODO/00_INDEX.todo`, `docs/README.md` and the affected
workstream and chapter. Follow `CONTRIBUTING.md` and
`docs/09-development/README.md`. Private continuity lives in the ignored
`.agent-context` store; never mirror it to issues or public documentation.

## Development discipline

- Keep stable numbered `.todo` workstreams and their eight required fields.
  Index and perpetual ledger are not feature issues.
- Keep each actual workstream mirrored to one issue and one configured Project
  item. Preview before applying; preserve human edits and stop on conflicts.
  See `docs/09-development/github-tracking.md`.
- Implement one owner-selected vertical slice at a time. Never interpret a
  roadmap as authority to implement, install, deploy or activate tools.
- Use typed tool contracts and OS adapters when implementation is authorized.
  Do not scatter OS checks throughout UI code or offer a generic arbitrary-command
  runner as a shortcut to a tool model.
- Default to ordinary-user execution. Design explicit, narrow consent for
  state-changing or elevated actions. Never probe private content to populate demos.
- Surface unavailable prerequisites, errors, cancellation and partial results.
  Do not translate failure into success or a healthy empty result.
- Test isolated synthetic workflows, never the owner's active desktop session.
  Protect running builds, unsaved work and shared devices.
- Update affected chapters, diagrams, decisions, TODO evidence and causal ledger
  alongside behavior changes. Cite actual source symbols once they exist.
- Commit coherent verified milestones only within current authority. Verify both
  author and committer as Zanark; do not change global Git settings. **Do not add
  a Copilot Co-authored-by trailer.** Preserve any other required session trailer.
  Pushes, releases and deployments need their own authority.

## Current validation

There is no application build or application test command yet. Developer tracking
uses Python's standard library and `gh`; its offline checks are:

```powershell
python -m unittest discover -s tests -p "test_*.py"
```

Add the chosen application's real build/test commands here when the stack is
selected. A tracking check is not Windows application qualification.
