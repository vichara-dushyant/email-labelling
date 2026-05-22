import logging
import os
from contextlib import asynccontextmanager

from beanie import init_beanie
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from motor.motor_asyncio import AsyncIOMotorClient
from pydantic import BaseModel

from libs.config import get_configs
from libs.schema.labelled_email_schema import LabelledEmail
from libs.schema.unibox_users_schema import UniboxUser
from services.categorize import categorize
from services.gmail_api import build_service, list_inbox_emails
from services.gmail_auth import get_credentials
from services.gmail_labels import apply_label, ensure_labels
from services.onboarding import run_onboarding
from src.routes.gmail_auth_routes import router as gmail_auth_router

load_dotenv()
os.environ.setdefault("OAUTHLIB_INSECURE_TRANSPORT", "1")  # allow HTTP in local dev

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    cfg = get_configs()
    client = AsyncIOMotorClient(cfg.mongodb_url)
    await init_beanie(database=client[cfg.mongodb_db_name], document_models=[UniboxUser, LabelledEmail])
    yield
    client.close()


app = FastAPI(title="Email Labeller", lifespan=lifespan)
app.mount("/static", StaticFiles(directory="static"), name="static")
app.include_router(gmail_auth_router)


@app.get("/", response_class=HTMLResponse)
async def index():
    with open("static/index.html") as f:
        return f.read()


@app.get("/emails/{user_email}")
async def get_labelled_emails(user_email: str, since: str | None = None):
    from datetime import datetime, timezone
    query = LabelledEmail.find(LabelledEmail.user_email == user_email)
    if since:
        try:
            parsed = datetime.fromisoformat(since)
            # Normalize to naive UTC regardless of whether tzinfo was present
            if parsed.tzinfo is not None:
                since_dt = parsed.astimezone(timezone.utc).replace(tzinfo=None)
            else:
                since_dt = parsed
            query = query.find(LabelledEmail.labelled_at >= since_dt)
        except ValueError:
            pass
    emails = await query.to_list()
    return {
        "user_email": user_email,
        "total": len(emails),
        "emails": [
            {
                "subject": e.subject,
                "sender": e.sender,
                "snippet": e.snippet,
                "body": e.body,
                "label": e.label,
                "status": e.status,
                "labelled_at": e.labelled_at.isoformat(),
                **({"error": e.error} if e.error else {}),
            }
            for e in emails
        ],
    }


class RunRequest(BaseModel):
    user_email: str


@app.post("/run")
async def run(req: RunRequest):
    user = await UniboxUser.find_one(UniboxUser.primary_email == req.user_email)
    if not user:
        raise HTTPException(status_code=404, detail="Account not connected. Please connect your Gmail account first.")
    results = await run_onboarding(user_id=user.user_id, user_email=req.user_email, limit=2) #####update it as you want
    labelled = sum(1 for r in results if r["status"] == "success")
    return {"labelled": labelled, "total": len(results), "results": results}


class OnboardRequest(BaseModel):
    user_email: str


@app.post("/onboard")
async def onboard(req: OnboardRequest):
    try:
        creds = await get_credentials(req.user_email)
    except ValueError as exc:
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
