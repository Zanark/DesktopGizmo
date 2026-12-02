# 10 - Development journey

The journey is a sequence of evidence gates, not a promise of implementation
dates. Only M0 is authorized for execution in the initial setup request.

| Milestone | Outcome | Workstream | Exit gate |
|---|---|---|---|
| M0 | Project foundation | [dg-01](../../TODO/01_PROJECT_FOUNDATION.todo) | Navigable docs, tracking, context and verified publication |
| M1 | Product choices | [dg-02](../../TODO/02_PRODUCT_DECISIONS.todo) | Owner selects the first workflow and support/effect boundaries |
| M2 | Stack and host skeleton | [dg-03](../../TODO/03_ARCHITECTURE_AND_STACK.todo) | Reproducible build and verified capability/host contracts |
| M3 | First Windows tool | [dg-04](../../TODO/04_FIRST_WINDOWS_TOOL.todo) | Actual UI-to-native workflow and truthful failure behavior |
| M4 | Qualified candidate | [dg-05](../../TODO/05_QUALITY_AND_DELIVERY.todo) | Named target evidence, packaging and recovery |
| M5 | Additional OS | [dg-06](../../TODO/06_ADDITIONAL_OS_SUPPORT.todo) | Explicit platform selection and native target qualification |

```mermaid
flowchart TD
    A[M0 - Foundation] -->|owner's next brief| B[M1 - Product choices]
    B -->|agreed requirements| C[M2 - Stack and host]
    C -->|working contracts| D[M3 - First Windows tool]
    D -->|real workflow evidence| E[M4 - Qualified candidate]
    E -->|separate owner decision| F[M5 - Additional OS, deferred]
```

Figure 10.1 - Dependency flow; arrows are prerequisites, not automatic activation.

## Decision register

- [ADR-0001 - Windows-first, capability-aware direction](decisions/0001-windows-first.md)
  records the actual brief.
- Stack, first tool, minimum Windows version, unavailable-tool presentation,
  state storage and distribution are **undecided**, not implicitly approved.
  Record their decisions after the owner supplies requirements.

## Next boundary

Finish M0, then wait. Do not start the first product tool, choose Electron or
.NET, install an SDK, create an installer, or enable CI just because a future
workstream mentions it.
