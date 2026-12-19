# Core CRM API

The sales API is under /api/tenants/{tenant_id}/. Resources include accounts, contacts, leads, opportunities, and tasks. Append the plural resource name for a collection or a record UUID for detail. GET lists or reads, POST creates, and PATCH updates.

Collection GETs keep the original array response when no list-query parameters are sent. Supplying any of `page`, `page_size`, `q`, `sort`, `state`, or `ids` opts into a bounded response: `{count, page, page_size, results}`. Pages start at 1; `page_size` defaults to 20 and may be at most 100. `q` is a case-insensitive substring search over the resource's text fields, limited to 200 characters. `sort` accepts `newest` (default), `oldest`, or `name`; all sorts include the record ID as a stable tie-breaker. `state` filters the resource's status, stage, kind, or active value where available. `ids` accepts 1–100 comma-separated record UUIDs for resolving relationship labels; IDs from another tenant do not appear. Invalid page, size, sort, ID, or unsupported state filter returns 400. All list queries apply tenant membership and tenant scoping before search, filtering, count, and pagination.

HTTP Basic authentication uses an active Django user. Each request checks current tenant membership. Contact and opportunity account references, and task references to contacts, leads or opportunities, are restricted to records within the same tenant. A task may refer to at most one CRM record. Deploy credentials over HTTPS.

Lead statuses are new, contacted, qualified, disqualified and converted. Opportunity stages are qualification, proposal, negotiation, won and lost. Tasks are open or done. Amounts are decimal values with a three-character currency field. These are initial API fields, and stage transition policy, ownership, audit history and workflow automation remain to be implemented.

Tenant provisioning, role-level permissions, recoverable deletion and PostgreSQL row-level security are pending. The migration was generated, but migrations and runtime behavior have not been checked in this work session at the user's request.

POST /api/tenants/{tenant_id}/leads/{lead_id}/convert/ converts a lead once. It copies contact details, optionally creates an account from the lead company, and creates an opportunity when opportunity_name is provided. An existing account UUID may be supplied. Conversion locks the lead and runs in one database transaction, so retries return the same contact and opportunity IDs. Disqualified leads cannot be converted.

GET /api/tenants/{tenant_id}/dashboard/ returns account and contact totals, active leads, open tasks, opportunity stage counts and won revenue grouped by currency. Provision a tenant for an existing user with python backend/manage.py provision_tenant --name "Tenant Name" --username existing-user. The command prints the tenant UUID.

GET /api/tenants/{tenant_id}/settings/ returns the workspace name and brand color. PATCH on that route accepts name and a six-digit hexadecimal brand_color for tenant administrators. The browser workspace includes a settings form.

Tenant administrators can create field definitions with POST /api/tenants/{tenant_id}/fields/ and update labels, required status or active status with PATCH /api/tenants/{tenant_id}/fields/{id}/. GET is available to tenant members. A definition specifies resource (accounts, contacts or leads), key, label and type (text, number, boolean or date). Resource, key and type are fixed after creation. Account, contact and lead records accept custom_data objects whose keys and values are validated against active definitions. Required fields are enforced when creating new records or supplying custom_data in updates.


Support cases are available at /api/tenants/{tenant_id}/cases/. A case has a subject, description, priority, status and optional contact from the same tenant. Product catalog records are available at /api/tenants/{tenant_id}/products/. Product SKU is unique within a tenant and unit price must be nonnegative. Both resources support list, create, read and partial update. The browser workspace includes these modules.

Campaigns are available at /api/tenants/{tenant_id}/campaigns/. Contact consent is recorded with POST /api/tenants/{tenant_id}/contacts/{contact_id}/consent/ using granted and source. Each change creates an append-only event with the actor and time. GET /api/tenants/{tenant_id}/campaigns/{campaign_id}/audience/ previews contacts whose latest consent event grants permission. Campaign creation and audience preview do not send messages.

GET /api/tenants/{tenant_id}/exports/{resource}/ downloads a CSV for accounts, contacts, leads, opportunities, tasks, cases, products, campaigns or quotes. Exports include only records from the member's tenant. Cell values that begin with spreadsheet formula prefixes are escaped before writing the CSV.

Quotes are available at /api/tenants/{tenant_id}/quotes/. POST accepts an account UUID and a nonempty lines array with product UUID and positive quantity. Products must be active and belong to the tenant, and all lines must share one currency. Creation snapshots each product name and price in one transaction. GET returns line details and a calculated total. PATCH accepts status transitions from draft to sent, then sent to accepted or rejected. The browser workspace can create one-line quotes and update their status. Quotes do not yet send external messages or create invoices.


Tenant administrators can create one draft invoice from an accepted quote with POST /api/tenants/{tenant_id}/quotes/{quote_id}/invoice/. The operation locks the quote and returns the existing draft on retry. GET /api/tenants/{tenant_id}/invoices/ and /invoices/{id}/ show the invoice number, source quote, snapshotted lines and total. Issuing, taxes, payment recording and external delivery are still pending.

Tenant administrators can list members with GET /api/tenants/{tenant_id}/members/, add an existing active user with POST and a username, change a role with PATCH /members/{id}/ and revoke access with DELETE /members/{id}/. Mutations lock the tenant and prevent removing or demoting its final administrator.

Tenant administrators can issue one-time member invitations with POST /api/tenants/{tenant_id}/invitations/ and an email address. The response returns a bearer token only once and must not be cached; the admin shares a link containing it in the URL fragment. GET lists the 100 most recent invitation statuses without tokens, and DELETE /invitations/{invitation_id}/ revokes a pending invitation. POST /api/invitations/accept/ accepts a token, username and password. A new user is created with password validation, or an existing user must provide the password for the account whose email matches the invitation. Acceptance is tenant-bound, expires after 48 hours, and cannot be replayed. Email delivery, abuse throttling and verified email ownership are still release requirements; the current admin-copied link is for the local development workflow.

Authenticated users can change their password with POST /api/auth/password/change/ using current_password and new_password. The current password must match and the new password must pass the configured validators. Success revokes all browser sessions for that user, so the user must sign in again. The workspace Settings screen provides this form to every member. Account recovery is not yet implemented.

Workspace administrators can create custom field definitions in the browser Settings screen. Record editors can supply values through the Custom fields (JSON) control.

Activity history is available at /api/tenants/{tenant_id}/activities/. POST records a note, call, meeting or email entry with summary, occurred_at and exactly one contact, lead or opportunity UUID from the same tenant. Entries keep the authenticated actor and are read-only after creation. GET can filter using contact, lead or opportunity query parameters. The browser workspace can create and list entries.

Tenant administrators can manage lead follow-up rules at /api/tenants/{tenant_id}/workflow-rules/. Each active rule creates one linked task when a new lead is created through the API. Lead creation and task creation share a database transaction. Workflow runs keep a unique rule and lead pair. The browser Settings screen can create, enable and disable rules.

POST /api/tenants/{tenant_id}/contacts/import/ accepts multipart form data with file, mode=preview or mode=commit, and an idempotency_key for commit. The CSV requires first_name and last_name, with optional email, phone and account columns. A batch accepts up to 2 MB and 1000 rows. Preview reports valid rows and row errors. Commit rejects a batch with errors, rejects duplicate tenant email addresses, creates all valid contacts in one transaction, and returns the prior result for a repeated key and identical file. The browser Contacts screen includes preview and import controls.
