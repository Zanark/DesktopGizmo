# 09 - Development and documentation

## The bounded loop

```mermaid
flowchart TD
    A[Owner-authorized outcome] --> B[Read code, contracts and current work]
    B --> C[Update one numbered workstream]
    C --> D[Implement the smallest complete slice]
    D --> E[Verify the real affected boundary]
    E --> F[Update book, decisions and causal ledger]
    F --> G[Preview and reconcile issue and Project]
    G --> H[Authorized coherent commit and delivery]
```

Figure 09.1 - Development workflow. A later stage does not grant authorization
for deployment or implementation beyond the selected outcome.

## Documentation contract

Use the development/documentation manual's planning, living-engineering-book,
causal-journal and GitHub-tracking modes. Avoid importing its PDF, source-atlas
or media-production modes without an actual need.

The book should read as connected chapters: begin with the problem and a
diagram, explain ownership and mechanism, work through an example, then cover
failure, alternatives and evidence. Give data structures/algorithms and design
principles their own substantive treatment when code warrants it. Do not
substitute file inventories for explanations.

Prefer top-to-bottom box-and-arrow diagrams. Label actual relationships and
caption figures. Mermaid source is canonical; a syntactically valid diagram
is not proof of rendered readability. Do not send project content to external
renderers. Add captioned real repository images when useful images exist;
there are no application screenshots to embed at foundation time.

| Change | Update together |
|---|---|
| Product choice | Product chapter, ADR, roadmap, workstream |
| Native operation or API | Architecture/tool chapter, source citations, failure tests |
| Algorithm/data contract | Chapter 04, worked example, invariants and focused checks |
| Visible UI | UI/user guidance, actual captures and accessibility evidence |
| Build/package | Prerequisites, exact commands, notices and delivery evidence |
| Workstream state | Local workstream/index, issue, Project and completion log |

Keep stable chapter/workstream IDs. Cite files and symbols once they exist;
never invent source citations for a proposed component. Append superseding
decisions instead of rewriting history.

## History and continuity

The [development ledger](../../TODO/07_DEVELOPMENT_LEDGER.todo) is the
canonical public project journal. Entries explain action, immediate effect,
reason, mechanism, evidence and consequence. This avoids a competing second
diary. Private session continuity stays ignored and is never issue content.

## Delivery

Review only owned intended changes, verify relevant checks and checkpoint
substantial coherent milestones when authorized. Verify Zanark author and
committer. Do not add a Copilot co-author trailer. Do not infer push or release
authority from commit readiness.

The current setup authorizes foundation commit/push and GitHub tracking, not
Actions activation, releases, cloud deployment, background services or product
implementation. See the [tracking adoption](github-tracking.md).
