"""Shared schema helpers."""


def clean_title(value: str) -> str:
    """Trim a title and reject an empty result."""

    cleaned = value.strip()
    if not cleaned:
        raise ValueError("Title cannot be empty.")
    return cleaned
