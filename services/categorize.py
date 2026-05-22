import os
from openai import AsyncOpenAI

CATEGORIES = ["Work", "Personal", "Finance", "Shopping", "Travel", "Social", "Promotions", "Updates"]

_client: AsyncOpenAI | None = None


def _get_client() -> AsyncOpenAI:
    global _client
    if _client is None:
        _client = AsyncOpenAI(api_key=os.getenv("OPENAI_API_KEY"))
    return _client


async def categorize(subject: str, sender: str, body: str) -> str:
    prompt = (
        f"Classify this email into exactly one of: {', '.join(CATEGORIES)}\n\n"
        f"Subject: {subject}\nFrom: {sender}\nBody:\n{body[:600]}\n\n"
        "Reply with only the category name, nothing else."
    )
    response = await _get_client().chat.completions.create(
        model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
        max_tokens=10,
        messages=[{"role": "user", "content": prompt}],
    )
    result = response.choices[0].message.content.strip()
    return result if result in CATEGORIES else "Updates"
