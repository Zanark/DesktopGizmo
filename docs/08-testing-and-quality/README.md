# 08 - Testing and quality

## Evidence ladder

Documentation authored, structural checks, behavior verified, native Windows
qualification, human acceptance and publication are distinct states. A green
tracking test does not mean DesktopGizmo itself runs.

There is currently no application build/test command. The only executable
infrastructure is developer TODO synchronization:

```powershell
python -m unittest discover -s tests -p "test_*.py"
```

These offline fixtures cover sync behavior, not Windows APIs or application UI.
They need Python's standard library, no package restore and no credentials.

## Future application checks

| Boundary | Required evidence when implemented |
|---|---|
| Descriptor and validation | Invalid inputs and stable identities; no native side effects |
| Capability query | Supported, unsupported, missing prerequisite and denied cases |
| Host/adapter | Exact operation, truthful errors, cancellation and partial effects |
| Actual UI | Real control invokes host and displays the resulting state |
| Native Windows | Actual named OS/build/architecture with disposable data |
| Stable/development lanes | Save/reopen survives candidate rebuild/restart/failure |
| Package | Exact candidate installs/launches and follows tested recovery steps |

Select relevant cases for each tool; do not add tests of constants or framework
behavior to inflate coverage. Bound resource-intensive tests. Never automate the
owner's active browser profile, desktop documents or real sensitive data.

## Visual and release gates

Inspect actual UI captures at representative sizes and keyboard paths once a
UI exists. Caption what each capture demonstrates; preserve originals. Add
sun/moon icons if a dark/light toggle is introduced.

Define performance budgets from actual requirements and observations, not
invented startup or latency numbers. Signing, public releases, telemetry and
CI/deployment activation require separate decisions and authority.
