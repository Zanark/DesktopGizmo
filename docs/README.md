# DesktopGizmo engineering book

This is the living source book for the project, not documentation for an
already-built application. It separates confirmed direction from proposed
design and grows with verified implementation.

| Chapter | Reader question |
|---|---|
| [01 - Product and scope](01-overview/README.md) | What are we building, and what is deliberately undecided? |
| [02 - Platform foundations](02-foundations/README.md) | What does OS-dependent availability actually mean? |
| [03 - Architecture](03-architecture/README.md) | Where should discovery, execution and OS ownership sit? |
| [04 - Data and algorithms](04-data-and-algorithms/README.md) | How should availability be evaluated, and what is not implemented? |
| [05 - Design principles](05-design-principles/README.md) | Which invariants keep a machine-interaction hub safe and maintainable? |
| [08 - Testing and quality](08-testing-and-quality/README.md) | What evidence establishes a real working tool? |
| [09 - Development and documentation](09-development/README.md) | How do changes, docs, tracking and delivery stay aligned? |
| [10 - Journey and decisions](10-roadmap/README.md) | What happens next, and which gates require the owner? |

Chapter numbers reserve 06 for real tool subsystems and 07 for the actual UI.
They will be authored when those subjects exist, not as empty implementation
claims. Start at 01 for the product story; maintainers can jump to 09 and the
[TODO index](../TODO/00_INDEX.todo).

**Reading contract:** diagrams labelled "proposed" describe design candidates,
not shipped execution paths. Markdown/Mermaid are canonical sources. No rendered
book, PDF, screenshots or documentation website is claimed by this edition.
