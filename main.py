import logging
import os

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from services.categorize import categorize
from services.gmail_api import build_service, list_inbox_emails
from services.gmail_auth import finish_oauth, get_credentials, start_oauth
from services.gmail_labels import apply_label, ensure_labels

load_dotenv()
# Required so Google OAuth works over plain HTTP in local dev
os.environ.setdefault("OAUTHLIB_INSECURE_TRANSPORT", "1")

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Email Labeller")
app.mount("/static", StaticFiles(directory="static"), name="static")


# ---------------------------------------------------------------------------
# UI
# ---------------------------------------------------------------------------

@app.get("/", response_class=HTMLResponse)
async def index():
    with open("static/index.html") as f:
        return f.read()


# ---------------------------------------------------------------------------
# OAuth flow
# ---------------------------------------------------------------------------

@app.get("/auth/start")
async def auth_start(request: Request):
    if not os.path.exists("client_secret.json"):
        raise HTTPException(
            status_code=500,
            detail="client_secret.json not found. Download it from Google Cloud Console "
                   "(APIs & Services > Credentials > OAuth 2.0 Client > Download JSON) "
                   "and place it in the project root.",
        )
    redirect_uri = str(request.base_url) + "auth/callback"
    auth_url = start_oauth(redirect_uri)
    return RedirectResponse(auth_url)


@app.get("/auth/callback")
async def auth_callback(request: Request):
    state = request.query_params.get("state", "")
    code = request.query_params.get("code", "")
    try:
        email = finish_oauth(state, code)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return RedirectResponse(f"/?email={email}&connected=true")


# ---------------------------------------------------------------------------
# Labelling
# ---------------------------------------------------------------------------

class OnboardRequest(BaseModel):
    user_email: str


@app.post("/onboard")
async def onboard(req: OnboardRequest):
    try:
        creds = await get_credentials(req.user_email)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    service = await build_service(creds)
    label_ids = await ensure_labels(service)
    emails = await list_inbox_emails(service, limit=5)

    results = []
    for email in emails:
        try:
            category = await categorize(email["subject"], email["sender"], email["body"] or email["snippet"])
            await apply_label(service, email["id"], label_ids[category])
            results.append({"subject": email["subject"], "sender": email["sender"], "label": category, "status": "ok"})
        except Exception as exc:
            logger.error("Failed on message %s: %s", email["id"], exc)
            results.append({"subject": email["subject"], "sender": email["sender"], "label": None, "status": "failed", "error": str(exc)})

    return {"labeled": sum(1 for r in results if r["status"] == "ok"), "results": results}
