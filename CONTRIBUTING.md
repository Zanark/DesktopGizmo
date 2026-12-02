# Contributing

DesktopGizmo is currently in its project-foundation phase. No application exists
yet, and no package installation or desktop configuration is required.

1. Read the [book](docs/README.md) and [workstream index](TODO/00_INDEX.todo).
2. Select an authorized bounded outcome; record its real dependencies and
   observable acceptance criteria before implementation.
3. Keep changes surgical. Reuse existing patterns, retain errors and failed
   hypotheses, and separate implemented facts from proposals.
4. Run the smallest relevant existing checks. Exercise the real user-visible
   boundary using disposable data; never automate the user's working profile.
5. Update the affected book chapter, decision record, workstream and
   [development ledger](TODO/07_DEVELOPMENT_LEDGER.todo).
6. Preview and synchronize that workstream's GitHub issue and Project item using
   the [tracking guide](docs/09-development/github-tracking.md).
7. When authorized, review staged changes and commit one coherent verified unit.
   Use verified Zanark author/committer identity. Omit the Copilot co-author
   trailer. Commit, push, deployment and human acceptance are separate gates.

Documentation sources are Markdown and Mermaid in this repository. Do not
silently replace them with generated PDFs or maintain a second drifting TODO
checklist. There is no documentation-site, PDF builder or background sync service.

See the [documentation maintenance contract](docs/09-development/README.md)
for chapter structure, diagrams, evidence and publication boundaries.
