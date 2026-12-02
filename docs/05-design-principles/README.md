# 05 - Design principles

These are adopted development constraints. Their enforcement must be demonstrated
in future code and tests; writing them here does not implement them.

| Principle | Concrete consequence | Failure to avoid |
|---|---|---|
| Explicit capability | Show actual per-tool prerequisites and reasons | Assuming Windows implies every tool works |
| Least privilege | Ordinary-user execution; narrow consent for chosen effects | Elevating the whole hub by default |
| Typed boundaries | Validate named operations and structured results | Passing arbitrary shell text from UI to host |
| Separation of concerns | Native behavior in adapters, presentation in UI | Scattered OS-specific branches in widgets |
| Truthful outcomes | Distinguish unavailable, failed, cancelled and partial | Reporting failure as an empty success |
| Small complete slices | Prove one useful workflow before a large catalogue | An impressive shell with nonworking controls |
| Evidence-backed support | Name qualified versions and scenarios | Claiming parity from simulated OS tests |
| Protected active use | Separate candidate outputs/profiles and coordinate switches | Replacing a running user's build or saves |

## Avoid architecture by ceremony

An adapter boundary is useful because OS behavior differs. A full third-party
plugin system, service container or distributed job engine is not justified by
the current brief. Introduce a pattern only when it solves a named, evidenced
problem and explain its trade-offs beside the actual source.

## Documentation is part of the interface

A user guide must describe controls that exist. A proposed screenshot is not
a real capture. A test pass is not user approval. Keep those distinctions in
workstreams, chapter text and delivery receipts.
