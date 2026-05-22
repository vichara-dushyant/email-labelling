# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

```bash
# Install dependencies
pip install -r requirements.txt

# Run the server (development)
uvicorn main:app --reload

# Run with explicit port
uvicorn main:app --reload --port 8000
```

MongoDB must be running locally on port 27017 before starting the server. Set `OAUTHLIB_INSECURE_TRANSPORT=1` is already handled in `main.py` for local HTTP OAuth.

## Environment Variables

Required in `.env`:

| Variable | Purpose |
|---|---|
| `MONGODB_URL` | MongoDB connection string |
| `MONGODB_DB_NAME` | Database name |
| `OPENAI_API_KEY` | For email categorization via GPT-4o-mini |
| `OPENAI_MODEL` | Model name (default: `gpt-4o-mini`) |
| `GMAIL_CLIENT_ID` | Google OAuth2 client ID |
| `GMAIL_CLIENT_SECRET` | Google OAuth2 client secret |
| `GMAIL_REDIRECT_URI` | OAuth2 callback URL (default: `http://localhost:8000/api/auth/gmail/callback`) |
| `REDIRECT_URL` | Post-auth redirect target (default: `http://localhost:8000`) |

## Architecture

Single-file FastAPI app (`main.py`) with a flat `services/` layer and Beanie ODM for MongoDB.

### Data flow

1. **Auth**: User hits `GET /api/auth/gmail/authorize?user_id=<id>` to start OAuth2. Google redirects to `/api/auth/gmail/callback`, which stores the refresh token in `UniboxUser.emails[]` in MongoDB.

2. **Labelling**: `POST /run` fetches stored credentials from MongoDB via `services/gmail_auth.py`, builds a Gmail API service, pulls inbox emails (skipping already-processed ones), calls OpenAI to classify into one of 8 categories, applies Gmail labels, and persists results to `LabelledEmail` collection.

3. **Legacy flow**: `POST /onboard` does the same without deduplication or DB persistence for results.

### Key modules

- `libs/config.py`: pydantic-settings `Settings` class, loaded once via `@lru_cache`. All config goes through `get_configs()`.
- `libs/schema/unibox_users_schema.py`: `UniboxUser` Beanie document; `emails` field holds list of OAuth-connected accounts with refresh tokens.
- `libs/schema/labelled_email_schema.py`: `LabelledEmail` Beanie document; one record per processed email, with `status: "success" | "failed"`.
- `services/gmail_api.py`: wraps Google API calls in `asyncio.to_thread` (the Google client library is sync-only).
- `services/gmail_labels.py`: creates the 8 category labels in Gmail on first use via `ensure_labels()`.
- `services/categorize.py`: single `categorize()` call to OpenAI; falls back to "Updates" on unexpected responses.
- `services/onboarding.py`: `run_onboarding()` orchestrates the full label pipeline with deduplication.
- `src/routes/gmail_auth_routes.py`: OAuth2 authorize + callback endpoints under `/api/auth/gmail`.

### Email categories

Fixed set defined in `services/categorize.py` and `services/gmail_labels.py`: `Work`, `Personal`, `Finance`, `Shopping`, `Travel`, `Social`, `Promotions`, `Updates`.

### Gmail API usage

All Gmail API calls are wrapped with `asyncio.to_thread` because `googleapiclient` is synchronous. The pattern used is `lambda`-captured calls inside `asyncio.to_thread` to avoid late-binding issues in loops.
