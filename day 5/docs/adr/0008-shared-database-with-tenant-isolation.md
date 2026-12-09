# ADR 8: Shared database with tenant isolation
Status: accepted

## Context
Multiple customer organisations share one PolicyDesk deployment, and zero cross-tenant leaks (`NFR-SEC-02`, `NFR-AI-07`) are required at small-team, low-budget scale.

## Options
One database per customer; one schema per customer; one shared database with `tenant_id` isolation.

## Decision
One shared database with `tenant_id` on every business query and cache key, backed by PostgreSQL Row Level Security (`FORCE ROW LEVEL SECURITY` in `db/postgres/schema_rls.sql`) when moving off SQLite.

## Consequences
One schema to migrate, back up, and monitor, with fast customer onboarding and low fixed cost. A missing `WHERE tenant_id = ?` clause in SQLite would leak rows unless caught by tests and the 50-case release gate; PostgreSQL RLS closes that gap at the database engine layer by denying rows when `app.tenant_id` is unset. Per-customer point-in-time restore or regional data pinning requires extra export or sharding work.

## Revisit when
An enterprise customer (`docs/PRD.md`) requires dedicated region residency, separate encryption keys, or physical database isolation by contract.
