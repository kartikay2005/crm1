# Integration API

Tenant administrators can issue integration tokens in the browser Settings screen or with POST /api/tenants/{tenant_id}/integration-tokens/ using a browser session. Obtain a browser session through POST /api/auth/session/ with Basic credentials; all other routes reject Basic credentials. The token request takes name, scope (read or write), and expires_in_days from 1 to 365. The response shows the bearer token once. Store it in the integration's secret manager. The CRM stores only a SHA-256 hash. GET lists token metadata and DELETE /api/tenants/{tenant_id}/integration-tokens/{id}/ revokes access.

Integrations send Authorization: Bearer <token> to tenant resource APIs. A read token allows GET, HEAD and OPTIONS. A write token also allows POST and PATCH. The token is bound to one tenant and to the administrator who issued it. Revoking that person's membership or disabling their user account makes the token unusable. Tenant settings, member management and token management require a browser session.

For example, GET /api/tenants/{tenant_id}/leads/ lists leads and POST /api/tenants/{tenant_id}/tasks/ creates a task. AI planning and briefing endpoints are optional. An external AI service can use these APIs under the tenant's chosen data-sharing arrangement. The CRM's built-in assistant uses a local model and performs no automatic external transfer.

## Manual and AI routes

The browser supports accounts, contacts, leads, opportunities, tasks, activities, cases, products, campaigns, quotes, invoice drafts, imports, exports and tenant configuration. The REST API exposes the same records for external systems. A user can create follow-up tasks manually at POST /api/tenants/{tenant_id}/tasks/ without calling an AI endpoint. The dashboard and CSV exports provide direct access to CRM data when no model is available.

An integration can use a read token for reporting or a write token for approved CRM operations. For example:

```http
GET /api/tenants/{tenant_id}/leads/ HTTP/1.1
Authorization: Bearer <token>
```

```http
POST /api/tenants/{tenant_id}/tasks/ HTTP/1.1
Authorization: Bearer <write-token>
Content-Type: application/json

{"title":"Call the lead","lead":"<lead-uuid>"}
```

The AI planning endpoints use the same tenant records and create tasks only after an authenticated user approves a stored proposal. External AI platforms can retrieve data and submit actions through these APIs with a tenant-issued token. The external platform controls its own model provider, data disclosure and retention settings.
