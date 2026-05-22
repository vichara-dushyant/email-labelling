from typing import List
from beanie import Document
from pydantic import BaseModel


class Email(BaseModel):
    email: str
    refresh_token: str
    type: str
    sending_limit: int = 0
    email_scope: bool = False
    calendar_scope: bool = False


class UniboxUser(Document):
    user_id: str
    primary_email: str
    emails: List[Email] = []

    class Settings:
        name = "unibox_users"
