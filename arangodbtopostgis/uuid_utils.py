"""UUID normalization for PostGIS identifiers."""

from typing import Any
from uuid import UUID


def normalize_uuid(value: Any) -> str | None:
    """Return a canonical UUID string, or ``None`` when the value is invalid."""
    if not isinstance(value, str):
        return None
    try:
        return str(UUID(value))
    except ValueError:
        return None
