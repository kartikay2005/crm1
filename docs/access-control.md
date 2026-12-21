# Current access-control review

The server accepts Basic credentials only at the browser-session sign-in endpoint. Other routes derive the acting user from a browser session or tenant-bound integration token. A tenant URL never grants access on its own. Tenant record viewsets check current membership and scope every queryset to that tenant; related record inputs use tenant-filtered querysets. Integration-token reads and writes require the token's scope and current user membership. Admin/configuration routes do not accept integration tokens.

| Operation | Member | Admin |
| --- | --- | --- |
| Sales records, tasks, cases, activities and quotes | Read and write | Read and write |
| Product catalog and campaigns | Read | Read and write |
| Record contact consent | No | Yes |
| Workflow rules and custom field definitions | Read | Read and write |
| Tenant settings, invitations, membership and integration tokens | No write | Manage |
| Invoice draft from accepted quote | No | Yes |
| AI follow-up planning and applying own proposal | Yes | Yes |
| CSV exports and dashboard | Read | Read |

Members join only by accepting an emailed invitation; direct username-based membership creation is disabled. An existing member's role can be changed only by an admin. The final admin cannot be demoted or removed.

Focused tests cover member denial for catalog, campaign and consent writes, admin success, cross-tenant list and record denial, revoked membership, invitation admin-only issue/revoke, AI proposal actor binding, and integration-token read/write scope, tenant binding and revocation. The rest of the route matrix still needs systematic negative tests, including malformed related IDs, stale permissions during long-running actions, and database-level isolation. This review is an application-level checkpoint, not a production authorization audit.
