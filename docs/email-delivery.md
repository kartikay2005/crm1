# Identity email delivery

Invitations and password recovery use a fixed `CRM_PUBLIC_BASE_URL` and `CRM_FROM_EMAIL`; the request host never determines a link. The link token lives in the URL fragment and is stored only as a hash in PostgreSQL. The invitation API returns metadata, never the token. An invitation proves control of the recipient mailbox when email delivery is configured to reach that mailbox. A local file outbox is a development simulation, not proof of ownership.

## Free local development

The ignored `.venv/local-runtime.env` uses `CRM_EMAIL_BACKEND=django.core.mail.backends.filebased.EmailBackend`, `CRM_EMAIL_FILE_PATH=D:/coding/crm1/.venv/mail-outbox`, `CRM_PUBLIC_BASE_URL=http://127.0.0.1:18080` and `CRM_FROM_EMAIL=crm@localhost`. Identity messages appear as files in the ignored outbox. Anyone who can read this directory can use the links; keep it private and clear old files after testing.

## SMTP when a public sender is available

The default SMTP host is `smtp-relay.brevo.com`, port 587 with TLS. Brevo currently offers a free plan with 300 email sends per day and transactional SMTP. A verified sender/domain and SMTP credentials are required before real delivery. Configure `CRM_PUBLIC_BASE_URL` with the public HTTPS origin, `CRM_FROM_EMAIL`, `CRM_SMTP_USER` and `CRM_SMTP_PASSWORD` as deployment secrets. `CRM_SMTP_HOST`, `CRM_SMTP_PORT` and `CRM_SMTP_TLS` can override the defaults. Do not commit credentials or use a local file backend in a customer deployment. See [Brevo's plan](https://help.brevo.com/hc/en-us/articles/208589409-About-Brevo-s-pricing-plans) and [SMTP setup](https://help.brevo.com/hc/en-us/articles/7924908994450-Send-transactional-emails-using-Brevo-SMTP).

The current code sends synchronously. Before customer release, add a durable email queue with retry and delivery monitoring, verify mail failure behavior, and test account-enumeration timing and sender reputation with a real provider.
