import logging
from datetime import datetime

from libs.schema.labelled_email_schema import LabelledEmail
from services.categorize import categorize
from services.gmail_api import build_service, list_inbox_emails
from services.gmail_auth import get_credentials
from services.gmail_labels import apply_label, ensure_labels

logger = logging.getLogger(__name__)


async def run_onboarding(user_id: str, user_email: str, limit: int = 2) -> list[dict]:
    creds = await get_credentials(user_email)
    service = await build_service(creds)
    label_ids = await ensure_labels(service)

    already_processed = await LabelledEmail.find(
        LabelledEmail.user_email == user_email
    ).to_list()
    skip_ids = {e.message_id for e in already_processed}

    emails = await list_inbox_emails(service, limit=limit, skip_ids=skip_ids)

    results = []
    for email in emails:
        try:
            category = await categorize(
                email["subject"], email["sender"], email["body"] or email["snippet"]
            )
            await apply_label(service, email["id"], label_ids[category])
            await LabelledEmail(
                user_id=user_id,
                user_email=user_email,
                message_id=email["id"],
                subject=email["subject"],
                sender=email["sender"],
                snippet=email["snippet"],
                body=email.get("body"),
                label=category,
                status="success",
                labelled_at=datetime.utcnow(),
            ).insert()
            results.append({"subject": email["subject"], "sender": email["sender"], "label": category, "status": "success"})
        except Exception as exc:
            logger.error("Failed to label %s: %s", email["id"], exc)
            await LabelledEmail(
                user_id=user_id,
                user_email=user_email,
                message_id=email["id"],
                subject=email["subject"],
                sender=email["sender"],
                snippet=email["snippet"],
                body=email.get("body"),
                status="failed",
                error=str(exc),
                labelled_at=datetime.utcnow(),
            ).insert()
            results.append({"subject": email["subject"], "sender": email["sender"], "label": None, "status": "failed", "error": str(exc)})

    return results
