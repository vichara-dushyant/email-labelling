---
description: Manually verify a feature works end-to-end in the running email-labelling app
allowed-tools: Bash(curl:*), Bash(uvicorn:*), Read
---

Verify the target feature works correctly in the running app. Do not rely on unit tests alone — confirm real behavior.

## Steps

1. Ensure the server is running:
   ```
   uvicorn main:app --reload --port 8000
   ```
   If not, start it and wait for "Application startup complete."

2. Check MongoDB is reachable (the app will fail on startup if not).

3. Run the relevant verification steps for the feature being tested:

**Auth flow:**
```
curl http://localhost:8000/api/auth/gmail/authorize?user_id=test-user-1
# Open the returned auth_url in a browser and complete OAuth
# Confirm redirect lands at REDIRECT_URL with ?gmail_connected=true
```

**Label pipeline (`POST /run`):**
```
curl -X POST http://localhost:8000/run \
  -H "Content-Type: application/json" \
  -d '{"user_email": "your@gmail.com"}'
# Expect {"labelled": N, "total": N, "results": [...]}
# Check Gmail inbox for applied labels
# Check MongoDB labelled_emails collection for persisted records
```

**Fetch labelled emails (`GET /emails/{user_email}`):**
```
curl "http://localhost:8000/emails/your@gmail.com"
curl "http://localhost:8000/emails/your@gmail.com?since=2024-01-01T00:00:00"
```

4. For each result, confirm:
   - Status codes are correct (200, 404, 400 as appropriate)
   - Error cases return meaningful `detail` messages
   - No unhandled exceptions in server logs

5. Report: what passed, what failed, and any log output that indicates a bug.
