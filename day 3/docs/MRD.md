# Market Requirements Document (MRD): PolicyDesk

> **Evidence status:** No live staff interviews have been conducted yet. Every number in this document is marked **`[ASSUMED]`** and must be replaced with **`[MEASURED]`** findings from interviews and pilot telemetry before committing to general rollout.

## Intent
Give employees fast, verifiable answers from only the internal policy documents they are authorized to read—and draft a routed helpdesk ticket when no policy answers their question.

## Problem & Current Workarounds
Employees waste time digging through scattered policy documents or messaging HR and IT directly for routine rules (leave, travel, passwords, expenses, on-call). Support staff answer the same policy questions repeatedly, responses vary depending on who replies, and administrators lack visibility into what staff are asking or whether sensitive department policies are exposed improperly.

## Target Users
| User | Who they are | Core need | Current pain |
| --- | --- | --- | --- |
| **Employee** | Any staff member in a tenant org | A quick, accurate answer backed by a policy citation | Hunts across multiple folders/docs or waits on HR/IT replies |
| **Support agent** | HR / IT / Ops helpdesk staff | Fewer repetitive policy questions and cleanly routed escalations | Answers the same routine questions daily (`[ASSUMED]` high repeat volume) |
| **Administrator** | Tenant IT / security / policy owner | Access control, cost control, and an audit trail | Cannot see usage, spend, or verify who accessed which policy |

## Alternatives (Including Doing Nothing)
| Option | Strengths | Weaknesses |
| --- | --- | --- |
| **Do nothing** | `$0` `[ASSUMED]` direct software cost | Staff time lost searching and helpdesk repeat load persist |
| **Shared folder search / static FAQ** | Low setup cost, predictable behavior | Keyword search misses intent; staff still read long files; FAQs go stale |
| **Buy off-the-shelf SaaS assistant** | Fast initial deployment | Per-seat pricing, external data residency concerns, weak fit with custom tenant/department ACLs |
| **Build PolicyDesk** | Enforces tenant + department access rules before retrieval, cites exact sources, fits budget caps | Engineering, maintenance, and LLM inference costs |

## Success Measures (Pilot Targets)
- **`60%` `[ASSUMED]`** of pilot questions receive a correct answer with a valid document + section citation.
- **`30%` `[ASSUMED]`** reduction in repeat policy tickets to the helpdesk after **`1 month` `[ASSUMED]`** of pilot use.
- **`0` `[ASSUMED]`** responses that leak content from an unauthorized tenant or department document.
- **`<= 3 seconds` `[ASSUMED]`** 95th-percentile response latency during normal pilot traffic.

## Stop Conditions (When We Halt or Pivot)
- Accuracy stays below **`40%` `[ASSUMED]`** correctly cited answers after **`2` `[ASSUMED]`** rounds of retrieval and prompt tuning.
- **`>= 1` `[ASSUMED]`** confirmed cross-tenant or cross-department access leak occurs that cannot be immediately fixed and covered by an automated regression test.
- Monthly LLM + hosting cost exceeds the estimated dollar value of staff and support hours saved after **`1 month` `[ASSUMED]`**.

## Three Key Reasons PolicyDesk Could Fail
1. **Low trust from stale or uncited policies:** If source docs contradict each other or citations look vague, employees will still message HR/IT to double-check.
2. **Access-control leakage risk:** One leak across departments (e.g., HR vs. Engineering) or tenants destroys admin trust immediately.
3. **Weak unit economics:** If model + infra cost per active user exceeds support time saved, buyers will revert to a static FAQ.

## Interview Plan (To Replace `[ASSUMED]` With `[MEASURED]`)
Ask at least **`5` `[ASSUMED]`** employees and **`2` `[ASSUMED]`** support agents:
1. Walk me through the last policy question you had—how did you search, and how many minutes (`[MEASURED]` target) did it take?
2. How often per week (`[MEASURED]` target) do you ask or answer the same policy rule in chat/tickets?
3. What would make you trust—or immediately stop trusting—an automated policy answer?
4. Which internal documents must never be visible outside a specific department?
