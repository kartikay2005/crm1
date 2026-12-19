# CRM Studio AI

An AI-first CRM in development. The assistant is the primary workspace. It retrieves bounded tenant data, proposes typed business actions, and waits for the user to approve writes. The existing sales, service, marketing and commerce records are the business system the assistant operates on.

The first live AI flow uses a local qwen2.5 model through Ollama. It can review lead activity and propose follow-up tasks. The server validates proposed lead IDs, task titles and current membership, then creates approved tasks in one transaction. Model output cannot write records directly. Every business operation also has a manual CRM screen or REST API. The local model is optional. Administrators can issue scoped, revocable integration tokens for external systems and hosted AI services they choose to connect.

Local development is configured at http://127.0.0.1:18080/ while the CRM and Ollama terminal sessions are running. Demo login details are in the ignored .venv/demo-credentials.txt file. Local PostgreSQL uses port 55439 and Ollama uses port 11435. The AI feature has not been exercised with a live prompt in this session.
## ADR-001: Python-first modular monolith
Django + DRF, PostgreSQL, Next.js/TypeScript, Celery/Redis, S3-compatible storage; pgvector optional. Prefer modular monolith over microservices to reduce deployment cost and distributed failure modes. Shared SaaS uses tenant-scoped records, composite tenant constraints, explicit authorization and PostgreSQL RLS as defense in depth; dedicated installations use separate database and storage. API, worker and UI are independently deployable. Workers consume durable outbox events with idempotency keys, retries and dead-letter handling. AI uses permission-checked application services, not direct database writes. Initial capacity target (unverified): 10 tenants, 20 concurrent users, 100k records per tenant; benchmark before commercial claims. Provider outages degrade optional integrations; database outage fails closed. Extract services only when measured scaling or isolation requires it.

## Scope
Sales: leads, accounts, contacts, opportunities, activities, forecasting, territories. Marketing: campaigns, segments, consent. Service: cases, SLAs, knowledge. Commerce: catalog, quotes, orders, invoices. Platform: custom objects/fields/layouts, relationships, workflow, approvals, reports, dashboards, search, notifications, audit, sharing, RBAC, white label, entitlements, provisioning, APIs/webhooks, integrations, AI actions, customer portal, accessibility, localization, currency/time zones. Operations: backups, restore, observability, upgrades, incident response.

## Data lifecycle
Stage imports; map fields and external IDs; validate types and tenant relationships; preview and deduplicate; insert/update/upsert with idempotency, row errors, resumable batches and reconciliation. Preserve source identifiers and relationship mapping. Export with authorization and spreadsheet injection protection. Soft delete, restore, archive, retention and legal holds; separately authorized purge of related files, caches, indexes and embeddings; backup expiry and restore-time deletion replay. Define cascade/restrict semantics per relationship. Migrations use expand/backfill/contract with tested recovery; no destructive schema changes without backup and approval. Audit events minimize personal data.

## Implementation ledger (planned)
1. Foundation: backend/pyproject.toml, backend/config/, backend/tests/test_health.py, compose.yaml, .env.example, .gitignore. Test health endpoint and configuration; run pytest and docker compose config. No secrets. 
2. Identity: backend/apps/identity/, backend/apps/tenancy/, tests/test_isolation.py. Test cross-tenant read/write denial, membership, roles, RLS with non-owner DB role; run PostgreSQL integration tests. Rollback: compatible migrations only.
3. CRM: backend/apps/crm/, tests/test_lead_conversion.py. Test atomic conversion, ownership, pipeline transitions and CRUD permissions.
4. Data: backend/apps/data_lifecycle/, tests/test_import.py and test_deletion.py. Test dry run, retries, duplicates, reconciliation, restore, purge and legal hold.
5. Configuration and workflows: backend/apps/configuration/, backend/apps/workflows/. Test schema versioning, approvals, idempotent events and retries.
6. UI: frontend/, frontend/e2e/. Test login, lead-to-deal, import and recovery using Playwright.
7. Service, marketing, commerce, reporting, integrations and AI: separate domain apps; acceptance tests per module, permission and audit checks.
8. Commercial and release: tenant provisioning, entitlements, deployment, backup restore drill, security review, load tests and live smoke checks.

Each behavior change starts with a failing test; each milestone has fresh verification and review. Free hosting is a demo target, not a commercial SLA. Hosting provider, legal retention policy, license and production capacity remain unresolved. Public repository: synthetic data only.

## References
- https://www.salesforce.com/sales/cloud/guide/
- https://help.salesforce.com/s/articleView?id=xcloud.import_which_data_import_tool.htm&language=en_US&type=5
- https://help.salesforce.com/s/articleView?id=sf.data_quality.htm&language=en_US&type=5
- https://help.salesforce.com/s/articleView?id=000387294&language=en_US&type=1
