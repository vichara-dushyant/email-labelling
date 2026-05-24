---
  # Email Labelling

  An async FastAPI service that connects to Gmail via OAuth2, classifies inbox emails using GPT-4o-mini, and automatically applies Gmail labels. Processed emails are persisted
  to MongoDB via Beanie ODM.

  ## Features

  - Gmail OAuth2 authentication (per-user refresh token storage)
  - AI-powered email classification into 8 categories: `Work`, `Personal`, `Finance`, `Shopping`, `Travel`, `Social`, `Promotions`, `Updates`
  - Automatic Gmail label creation and application
  - Deduplication: skips already-processed emails
  - Async throughout; Google API calls offloaded via `asyncio.to_thread`
  - Simple HTML frontend served at `/`

  ## Tech Stack

  - **FastAPI** + **Uvicorn**
  - **Beanie** (MongoDB ODM) + **Motor** (async driver)
  - **OpenAI** (GPT-4o-mini for categorization)
  - **Google Gmail API** (via `google-api-python-client`)

  ## Prerequisites

  - Python 3.11+
  - MongoDB running on `localhost:27017`
  - Google Cloud project with Gmail API enabled and OAuth2 credentials
  - OpenAI API key

  ## Setup

  ```bash
  pip install -r requirements.txt
  ```

  Create a `.env` file in the project root:

  ```env
  MONGODB_URL=mongodb://localhost:27017
  MONGODB_DB_NAME=email_labelling
  OPENAI_API_KEY=sk-...
  OPENAI_MODEL=gpt-4o-mini
  GMAIL_CLIENT_ID=your-client-id.apps.googleusercontent.com
  GMAIL_CLIENT_SECRET=your-client-secret
  GMAIL_REDIRECT_URI=http://localhost:8000/api/auth/gmail/callback
  REDIRECT_URL=http://localhost:8000
  ```

  ## Running

  ```bash
  uvicorn main:app --reload --port 8000
  ```

  Open `http://localhost:8000` in your browser.

  ## API Endpoints

  | Method | Path | Description |
  |--------|------|-------------|
  | GET | `/` | HTML frontend |
  | GET | `/api/auth/gmail/authorize` | Start Gmail OAuth2 flow (`?user_id=<id>`) |
  | GET | `/api/auth/gmail/callback` | OAuth2 callback; stores refresh token |
  | POST | `/run` | Fetch and label inbox emails for a user |
  | POST | `/onboard` | Legacy: label emails without deduplication |
  | GET | `/emails/{user_email}` | Retrieve labelled emails (`?since=<iso-datetime>`) |

  ## Architecture

  ```
  main.py                        # FastAPI app, lifespan DB init, core endpoints
  libs/
    config.py                    # pydantic-settings config, loaded via lru_cache
    schema/
      unibox_users_schema.py     # UniboxUser Beanie document (OAuth tokens)
      labelled_email_schema.py   # LabelledEmail Beanie document (results)
  services/
    gmail_auth.py                # Credential retrieval from MongoDB
    gmail_api.py                 # Gmail API wrappers (asyncio.to_thread)
    gmail_labels.py              # Label creation and application
    categorize.py                # OpenAI classification call
    onboarding.py                # Full pipeline orchestration with deduplication
  src/routes/
    gmail_auth_routes.py         # /api/auth/gmail authorize + callback routes
  static/
    index.html                   # Frontend UI
  ```

  ## Data Flow

  1. User authenticates via `GET /api/auth/gmail/authorize?user_id=<id>`
  2. Google redirects to `/api/auth/gmail/callback`; refresh token saved to `UniboxUser` in MongoDB
  3. `POST /run` loads credentials, pulls unprocessed inbox emails, classifies each via OpenAI, applies Gmail labels, persists results to `LabelledEmail` collection

  ## Email Categories
  ---

  `Work` | `Personal` | `Finance` | `Shopping` | `Travel` | `Social` | `Promotions` | `Updates`

  Labels are created in Gmail automatically on first use via `ensure_labels()`.
