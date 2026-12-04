
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class NoteBase(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    content: str = ""
    is_pinned: bool = False


# Validate the data when creating a note.
class NoteCreate(NoteBase):
    pass


# Only update fields provided by the client.
class NoteUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    content: str | None = None
    is_pinned: bool | None = None


# Format note data returned by the API.
class NoteRead(NoteBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    created_at: datetime
    updated_at: datetime
    deleted_at: datetime | None = None
