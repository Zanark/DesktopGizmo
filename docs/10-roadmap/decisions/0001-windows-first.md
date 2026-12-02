# ADR-0001 - Windows-first, OS-aware tool hub

**Status:** Accepted product direction; implementation not started

**Date:** 2026-12-02

**Source:** Owner's initial DesktopGizmo brief

## Context

The owner describes a hub containing different tools for interacting with the
machine. Tool availability depends on the operating system, and Windows is
the first supported-platform goal.

## Decision

Plan Windows first while keeping per-tool OS/prerequisite boundaries explicit.
Establish the development journey, numbered TODOs and chaptered documentation
now. Wait for the owner's next instructions before selecting the application
framework or implementing a tool.

## Alternatives and limits

Supporting several OSes simultaneously is outside the initial direction.
A Windows-only implementation with OS checks scattered through the UI is an
engineering risk; a narrow adapter boundary is proposed for later evaluation,
not a framework already selected by the owner.

No specific technology comparison has been executed. The owner's rationale
for choosing Windows first was not supplied; do not invent one.

## Consequences and revisit trigger

First-tool requirements and the Windows support floor are the next decisions.
Additional OS work stays deferred until explicitly selected and qualified.
Revisit this ADR if the owner changes platform priority or the product boundary.
