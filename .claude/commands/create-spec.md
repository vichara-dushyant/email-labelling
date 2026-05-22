---
description: Create a feature spec for a new capability in the email-labelling project
allowed-tools: Read, Glob, Grep
---

Write a concise feature spec for the requested change. Tailor it to this project's stack: FastAPI, Beanie/MongoDB, Gmail API, OpenAI.

## Steps

1. Read relevant existing files to understand the current implementation before speccing anything new.
2. Produce a spec with the following sections:

---

## Feature: <name>

### Goal
One sentence: what problem this solves.

### API changes
- New or modified endpoints (method, path, request/response shape).
- New Beanie document fields or new collections, if any.

### Service changes
- Which modules in `services/` are added or modified.
- If categorization changes: note impact on `CATEGORIES` list and `LABEL_COLORS` dict (must stay in sync).
- If Gmail scopes change: note update needed in both `services/gmail_auth.py` and `src/routes/gmail_auth_routes.py`.

### Data flow
Step-by-step: from HTTP request through service calls to MongoDB write and response.

### Edge cases
- What happens if the Gmail token is expired or missing.
- What happens if OpenAI returns an unexpected category.
- Deduplication: how already-processed message IDs are handled.

### Out of scope
Explicit list of what this spec does NOT cover.

---

Keep the spec under one page. No implementation code — just enough detail to start coding without ambiguity.
