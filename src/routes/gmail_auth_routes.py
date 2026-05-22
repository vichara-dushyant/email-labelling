import asyncio
import base64
import json

from fastapi import APIRouter, HTTPException
from fastapi.responses import RedirectResponse
from google_auth_oauthlib.flow import Flow

from libs.config import get_configs
from libs.schema.unibox_users_schema import Email, UniboxUser

SCOPES = [
    "openid",
    "https://www.googleapis.com/auth/userinfo.email",
    "https://www.googleapis.com/auth/userinfo.profile",
    "https://mail.google.com/",
]

router = APIRouter(prefix="/api/auth/gmail", tags=["Gmail Auth"])


def _make_flow() -> Flow:
    cfg = get_configs()
    return Flow.from_client_config(
        {
            "web": {
                "client_id": cfg.gmail_client_id,
                "client_secret": cfg.gmail_client_secret,
                "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                "token_uri": "https://oauth2.googleapis.com/token",
            }
        },
        scopes=SCOPES,
        redirect_uri=cfg.gmail_redirect_uri,
    )


def _email_from_id_token(id_token: str) -> str:
    # JWT payload is the second segment; URL-safe base64, no signature needed
    part = id_token.split(".")[1]
    part += "=" * (-len(part) % 4)  # pad to multiple of 4
    payload = json.loads(base64.urlsafe_b64decode(part))
    return payload["email"]


@router.get("/authorize")
async def authorize(user_id: str):
    flow = _make_flow()
    auth_url, _ = flow.authorization_url(
        state=user_id,
        access_type="offline",
        prompt="consent",   # forces refresh_token every time
    )
    return {"auth_url": auth_url}


@router.get("/callback")
async def callback(code: str, state: str):
    user_id = state
    flow = _make_flow()

    try:
        await asyncio.to_thread(flow.fetch_token, code=code)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Token exchange failed: {exc}")

    creds = flow.credentials

    if not creds.refresh_token:
        raise HTTPException(
            status_code=400,
            detail="Google did not return a refresh_token. "
                   "Ask the user to revoke access at myaccount.google.com/permissions and retry.",
        )

    try:
        email = _email_from_id_token(creds.id_token)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Could not extract email from id_token: {exc}")

    # Upsert UniboxUser: replace matching email entry (or append if new)
    user = await UniboxUser.find_one(UniboxUser.user_id == user_id)
    new_entry = Email(
        email=email,
        refresh_token=creds.refresh_token,
        type="gmail",
        email_scope=True,
        calendar_scope=False,
    )

    if user:
        user.emails = [e for e in user.emails if e.email != email] + [new_entry]
        await user.save()
    else:
        await UniboxUser(user_id=user_id, primary_email=email, emails=[new_entry]).insert()

    return RedirectResponse(
        url=f"{get_configs().redirect_url}?gmail_connected=true&email={email}"
    )
