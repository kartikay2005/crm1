# AI-first CRM direction

The CRM uses a local Ollama model for its first AI operation. POST /api/tenants/{tenant_id}/ai/plan/ takes a natural language prompt and sends up to 50 active tenant lead summaries to the model on 127.0.0.1:11435. Each summary contains an ID, status and days since activity. The model returns an answer and proposed follow-up tasks. The server validates every lead ID and task title before storing a proposal that expires after ten minutes.

The browser AI assistant shows the proposal. Only a signed-in user who created it can call POST /api/tenants/{tenant_id}/ai/proposals/{proposal_id}/apply/. The app checks tenant membership again, locks the proposal and leads, and creates the approved tasks in one transaction. Repeated apply calls return the same task IDs. No external message is sent by this flow.

The local model is qwen2.5:7b. The endpoint returns 503 while Ollama is unavailable. Start Ollama with OLLAMA_HOST=127.0.0.1:11435. The current AI operations cover lead follow-up tasks and aggregate workspace briefings. The model is optional for every CRM record operation. Businesses can connect hosted AI systems through tenant-scoped integration tokens and REST APIs without running Ollama. Built-in hosted-provider adapters, scheduling, evaluations and more granular permissions remain to be built.


POST /api/tenants/{tenant_id}/ai/briefing/ answers a question from aggregate lead, opportunity, case and task metrics. It returns an answer and up to five highlights. This route sends only aggregated counts and amounts to the same local model. The browser AI assistant exposes the briefing alongside follow-up planning.
