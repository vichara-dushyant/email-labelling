import asyncio

# Gmail-compatible background/text colour pairs
LABEL_COLORS: dict[str, dict] = {
    "Work":       {"backgroundColor": "#4a86e8", "textColor": "#ffffff"},
    "Personal":   {"backgroundColor": "#16a766", "textColor": "#ffffff"},
    "Finance":    {"backgroundColor": "#e66550", "textColor": "#ffffff"},
    "Shopping":   {"backgroundColor": "#f691b3", "textColor": "#ffffff"},
    "Travel":     {"backgroundColor": "#43d692", "textColor": "#ffffff"},
    "Social":     {"backgroundColor": "#a479e2", "textColor": "#ffffff"},
    "Promotions": {"backgroundColor": "#fad165", "textColor": "#000000"},
    "Updates":    {"backgroundColor": "#999999", "textColor": "#ffffff"},
}


async def ensure_labels(service) -> dict[str, str]:
    """Return {label_name: gmail_label_id}, creating any that are missing."""
    raw = await asyncio.to_thread(
        lambda: service.users().labels().list(userId="me").execute()
    )
    existing = {lbl["name"]: lbl["id"] for lbl in raw.get("labels", [])}

    label_ids: dict[str, str] = {}
    for name, color in LABEL_COLORS.items():
        if name in existing:
            label_ids[name] = existing[name]
        else:
            created = await asyncio.to_thread(
                lambda n=name, c=color: service.users().labels()
                .create(userId="me", body={"name": n, "color": c})
                .execute()
            )
            label_ids[name] = created["id"]
    return label_ids


async def apply_label(service, message_id: str, label_id: str) -> None:
    await asyncio.to_thread(
        lambda: service.users().messages()
        .modify(userId="me", id=message_id, body={"addLabelIds": [label_id]})
        .execute()
    )
