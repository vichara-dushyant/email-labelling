from google.oauth2.credentials import Credentials

from libs.config import get_configs
from libs.schema.unibox_users_schema import UniboxUser

SCOPES = [
    "openid",
    "https://www.googleapis.com/auth/userinfo.email",
    "https://www.googleapis.com/auth/userinfo.profile",
    "https://mail.google.com/",
]


async def get_credentials(user_email: str) -> Credentials:
    user = await UniboxUser.find_one(UniboxUser.emails.email == user_email)  # type: ignore[attr-defined]
    if not user:
        raise ValueError(f"No account found for {user_email}. Please connect via /api/auth/gmail/authorize.")

    entry = next((e for e in user.emails if e.email == user_email), None)
    if not entry or not entry.refresh_token:
        raise ValueError(f"No refresh token stored for {user_email}. Re-authorize the account.")

    cfg = get_configs()
    return Credentials(
        token=None,
        refresh_token=entry.refresh_token,
        token_uri="https://oauth2.googleapis.com/token",
        client_id=cfg.gmail_client_id,
        client_secret=cfg.gmail_client_secret,
        scopes=SCOPES,
    )
