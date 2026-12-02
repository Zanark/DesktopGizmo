# 03 - Architecture

## Proposed ownership boundaries

No application framework has been selected. This component map is a proposal
to evaluate against the owner's first tool, not a source-derived implementation.

```mermaid
flowchart TD
    UI[Application shell and tool UI]
    CAT[Tool catalogue and capability presentation]
    HOST[Validated execution boundary]
    ADAPTER[Windows adapter]
    OS[Specific Windows APIs]
    UI -->|queries descriptors and availability| CAT
    UI -->|submits typed authorized request| HOST
    CAT -->|asks for safe capability checks| ADAPTER
    HOST -->|revalidates and delegates selected operation| ADAPTER
    ADAPTER -->|uses documented native capability| OS
    OS -->|returns data or explicit failure| ADAPTER
    ADAPTER -->|returns structured outcome| HOST
    HOST -->|presents outcome| UI
```

Figure 03.1 - Proposed separation of presentation, validation and native access.
Arrows show responsibility, not an unrestricted scripting channel.

The shell should not know how a native operation works. A descriptor should
explain a tool without executing it. The host should validate requests and
enforce relevant consent before invoking a named adapter operation. The
adapter owns native prerequisites and their errors.

## Failure, cancellation and restart

Unavailable is distinct from failed execution. Permission loss between
discovery and execution is an expected failure mode, not a reason to suppress
an error. Cancellation must describe what stopped and any effects already
completed. A UI timeout does not prove a native operation was undone.

Persistence, background jobs and restart recovery are undecided. If the first
tool requires them, document state ownership and recovery before implementation.
Avoid a persistence framework or plugin runtime with no concrete requirement.

## Decision gate

Compare candidate stacks using actual native API needs, accessible desktop UX,
testability, package footprint, maintenance cost and future adapter boundaries.
Record alternatives and evidence in a new ADR before adding manifests or
dependencies. Electron, .NET and other stacks remain candidates, not approvals.

See [dg-03](../../TODO/03_ARCHITECTURE_AND_STACK.todo) and
[the decision register](../10-roadmap/README.md#decision-register).
