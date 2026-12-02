# 01 - Product and scope

## The motivating problem

The owner wants a tool hub: one place to access different utilities that
interact with the machine. A tool available on one OS may be impossible or
require different permissions on another. Windows is the initial target.

These are explicit product requirements from the December 2, 2026 brief.
They do not establish the first tool, UI framework, background service,
automation API or distribution channel.

## The intended experience

The proposed experience is to discover a tool, understand whether it can run,
provide validated inputs, explicitly authorize relevant effects and see a
truthful result. A missing prerequisite should explain what is unavailable;
it must not look like a successful run with no results.

```mermaid
flowchart TD
    A[Owner chooses a workflow] -->|defines| B[Tool requirements]
    B -->|constrained by| C[Current OS and prerequisites]
    C -->|allows or explains unavailability| D[Tool interaction]
    D -->|reports| E[Result, cancellation or explicit failure]
```

Figure 01.1 - Proposed product flow. No operation is currently implemented.

## Confirmed and open

| Confirmed | Not decided |
|---|---|
| Hub containing multiple machine-interaction tools | First tool and initial catalogue |
| Availability depends on OS | Hide versus show unavailable tools |
| Windows first | Supported Windows editions/builds and CPU architectures |
| Development/manual-driven documentation setup now | Application framework, persistence and packaging |
| Owner provides the next steps after setup | Privileged tools, plugins, network use or background behavior |

The foundation includes planning and developer tracking only. It must not
install dependencies for an assumed stack, start a service, scan user content,
modify machine settings or promise other-OS support.

See [ADR-0001](../10-roadmap/decisions/0001-windows-first.md) and
[dg-02](../../TODO/02_PRODUCT_DECISIONS.todo).
