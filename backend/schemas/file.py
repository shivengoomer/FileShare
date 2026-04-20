from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel


class FileResponse(BaseModel):
    id: uuid.UUID
    room_id: uuid.UUID
    filename: str
    original_filename: str
    size: int
    content_type: str
    checksum: str | None = None   # SHA-256 hex digest; None for legacy files
    uploaded_at: datetime

    # --- CNN-based file intelligence fields ---
    file_type: str | None = None
    confidence: float | None = None
    threat_score: float | None = None
    tags: list[str] | None = None
    is_quarantined: bool = False

    model_config = {"from_attributes": True}
