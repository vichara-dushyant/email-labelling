import asyncio
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import Flow
from googleapiclient.discovery import build

SCOPES = [
    "https://www.googleapis.com/auth/gmail.readonly",
    "https://www.googleapis.com/auth/gmail.labels",
    "https://www.googleapis.com/auth/gmail.modify",
]

# In-memory state store keyed by OAuth state string
_pending: dict[str, Flow] = {}


def start_oauth(redirect_uri: str) -> str:
    """Create an auth URL and return it. State is stored in _pending."""
    flow = Flow.from_client_secrets_file("client_secret.json", scopes=SCOPES, redirect_uri=redirect_uri)
    auth_url, state = flow.authorization_url(prompt="consent", access_type="offline")
    _pending[state] = flow
    return auth_url


def finish_oauth(state: str, code: str) -> str:
    """Exchange the code for credentials, save the token, return the user's email."""
    flow = _pending.pop(state, None)
    if flow is None:
        raise ValueError("Invalid or expired OAuth state.")
    flow.fetch_token(code=code)
    creds = flow.credentials

    # Fetch email from Gmail profile (no extra scopes needed)
    svc = build("gmail", "v1", credentials=creds)
    profile = svc.users().getProfile(userId="me").execute()
    email = profile["emailAddress"]

    Path("credentials").mkdir(exist_ok=True)
    Path(f"credentials/{email}.json").write_text(creds.to_json())
    return email


async def get_credentials(user_email: str) -> Credentials:
    token_path = Path("credentials") / f"{user_email}.json"
    if not token_path.exists():
        raise FileNotFoundError(f"No token for {user_email}.")
    creds = Credentials.from_authorized_user_file(str(token_path), SCOPES)
    if not creds.valid and creds.expired and creds.refresh_token:
        await asyncio.to_thread(creds.refresh, Request())
        token_path.write_text(creds.to_json())
    return creds
