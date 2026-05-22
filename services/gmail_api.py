import asyncio
import base64

from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build


async def build_service(creds: Credentials):
    return await asyncio.to_thread(build, "gmail", "v1", credentials=creds)


async def list_inbox_emails(
    service,
    limit: int = 2,
    skip_ids: set[str] | None = None,
) -> list[dict]:
    skip_ids = skip_ids or set()
    # fetch a larger candidate pool so we can skip already-processed emails
    fetch_size = max(limit + len(skip_ids), 20)
    raw = await asyncio.to_thread(
        lambda: service.users().messages()
        .list(userId="me", labelIds=["INBOX"], maxResults=fetch_size)
        .execute()
    )
    candidates = [m for m in raw.get("messages", []) if m["id"] not in skip_ids]

    results = []
    for msg in candidates:
        if len(results) >= limit:
            break
        detail = await asyncio.to_thread(
            lambda m=msg: service.users().messages()
            .get(userId="me", id=m["id"], format="full")
            .execute()
        )
        headers = {h["name"]: h["value"] for h in detail["payload"].get("headers", [])}
        results.append({
            "id": msg["id"],
            "subject": headers.get("Subject", "(no subject)"),
            "sender": headers.get("From", ""),
            "snippet": detail.get("snippet", ""),
            "body": _extract_body(detail["payload"]),
        })
    return results


def _extract_body(payload: dict) -> str:
    if payload.get("body", {}).get("data"):
        return base64.urlsafe_b64decode(payload["body"]["data"]).decode("utf-8", errors="ignore")
    for part in payload.get("parts", []):
        if part.get("mimeType") == "text/plain" and part.get("body", {}).get("data"):
            return base64.urlsafe_b64decode(part["body"]["data"]).decode("utf-8", errors="ignore")
    return ""
