# 02 - Platform foundations

## OS support is not the same as tool availability

An OS name alone cannot establish that an operation will succeed. Windows
build/architecture, installed components, device presence, policy and the
current user's permissions may all matter. The exact prerequisites must come
from each selected tool, not from assumptions about this development machine.

Proposed availability states are: available, unsupported OS/version,
missing prerequisite and permission denied. Their final typed representation
belongs to [dg-03](../../TODO/03_ARCHITECTURE_AND_STACK.todo).

Discovery must not perform the state-changing action just to find out whether
it is possible. Capabilities may change between discovery and execution, so
the execution boundary must revalidate relevant conditions and report failures.

## Proposed support matrix

| Target | Current truth | Qualification required |
|---|---|---|
| Windows | First intended platform; no application yet | Named OS versions, CPU architectures and selected-tool scenarios |
| Additional OS | Deferred; none selected | Explicit owner scope, adapter implementation and native target checks |

Do not label all Windows targets "supported" because the project is developed
on Windows. A simulated OS unit test does not qualify a real OS.

## Permission boundary

Start with ordinary-user capability. Any later elevated operation needs a
defined narrow action, intelligible consent, validation immediately before
execution and a clear cancellation/error path. A generic admin shell is not
a substitute for tool-specific authorization.

These are adopted engineering guardrails, not evidence that a permissions
system exists. The first product brief decides which operations are needed.
