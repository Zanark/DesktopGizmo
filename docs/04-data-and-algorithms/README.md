# 04 - Data and algorithms

## What exists today

There is no application data model or implemented application algorithm.
This chapter defines the questions an implementation must answer. Developer
tracking scripts are infrastructure, not the machine-interaction engine.

## Proposed tool model

A useful initial descriptor would have a stable ID, display name, summary,
supported OS constraints, prerequisite check, input/result contract and effect
classification. The exact schema and language types remain undecided.
Display names must not serve as durable identities.

For a small built-in catalogue, a linear scan over descriptors is a simpler
starting point than a plugin resolver or search index. Evaluating N tools with
P prerequisite checks each costs O(N * P) checks, excluding native check cost.
Repeated expensive probes require measurement before introducing caching.

## Availability evaluation candidate

```mermaid
flowchart TD
    A[Read a tool descriptor] --> B{OS constraints satisfied?}
    B -->|no| C[Unsupported with reason]
    B -->|yes| D{Safe prerequisite checks pass?}
    D -->|no| E[Unavailable with actionable reason]
    D -->|yes| F[Available at observation time]
    F -->|user invokes tool| G[Revalidate at execution boundary]
```

Figure 04.1 - Proposed fail-explicit evaluation, not implemented logic.

Example: a hypothetical feature requiring an absent optional component should
be unavailable, not return an empty successful result. This example does not
select that feature for the roadmap. A cached "available" result must not
authorize execution after a prerequisite disappears.

When code exists, replace hypotheses with exact types, source-symbol citations,
worked examples, failure cases and measured complexity where relevant. Do not
describe a cache, dependency graph or scheduler as implemented prematurely.
