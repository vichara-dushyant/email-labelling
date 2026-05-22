from datetime import datetime
from typing import Optional
from beanie import Document
from pydantic import Field


class LabelledEmail(Document):
    user_id: str
    user_email: str
    message_id: str
    subject: str
    sender: str
    snippet: str
    body: Optional[str] = None
    label: Optional[str] = None
    status: str  # "success" | "failed"
    error: Optional[str] = None
    labelled_at: datetime = Field(default_factory=datetime.utcnow)

    class Settings:
        name = "labelled_emails"
