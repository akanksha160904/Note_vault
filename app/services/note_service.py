
from datetime import datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.note import Note
from app.models.user import User
from app.schemas import NoteCreate, NoteUpdate


# Find a note belonging to the current user.
def get_owned_note(
    db: Session, user: User, note_id: int, include_deleted: bool = False
) -> Note:
    note = db.get(Note, note_id)

    if (
        note is None
        or note.user_id != user.id
        or (not include_deleted and note.deleted_at is not None)
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Note not found",
        )

    return note


# Show only active notes, with pinned notes first.
def list_notes(db: Session, user: User) -> list[Note]:
    stmt = (
        select(Note)
        .where(Note.user_id == user.id, Note.deleted_at.is_(None))
        .order_by(Note.is_pinned.desc(), Note.updated_at.desc())
    )
    return list(db.scalars(stmt))


# Create a new note.
def create_note(db: Session, user: User, payload: NoteCreate) -> Note:
    note = Note(**payload.model_dump(), user_id=user.id)
    db.add(note)
    db.commit()
    db.refresh(note)
    return note


# Update only active notes.
def update_note(
    db: Session, user: User, note_id: int, payload: NoteUpdate
) -> Note:
    note = get_owned_note(db, user, note_id)

    changes = payload.model_dump(exclude_unset=True, exclude_none=True)
    for field, value in changes.items():
        setattr(note, field, value)

    db.commit()
    db.refresh(note)
    return note


# Soft delete: move a note to trash instead of removing its row.
def delete_note(db: Session, user: User, note_id: int) -> None:
    note = get_owned_note(db, user, note_id)
    note.deleted_at = datetime.now(timezone.utc).replace(tzinfo=None)
    db.commit()


# Show the current user's trashed notes, newest deletion first.
def list_trashed_notes(db: Session, user: User) -> list[Note]:
    stmt = (
        select(Note)
        .where(Note.user_id == user.id, Note.deleted_at.is_not(None))
        .order_by(Note.deleted_at.desc())
    )
    return list(db.scalars(stmt))


# Restore a note from trash.
def restore_note(db: Session, user: User, note_id: int) -> Note:
    note = get_owned_note(db, user, note_id, include_deleted=True)

    if note.deleted_at is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Note is not deleted",
        )

    note.deleted_at = None
    db.commit()
    db.refresh(note)
    return note


# Permanently delete a note that is already in trash.
def permanently_delete_note(db: Session, user: User, note_id: int) -> None:
    note = get_owned_note(db, user, note_id, include_deleted=True)

    if note.deleted_at is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Move the note to trash before permanently deleting it",
        )

    db.delete(note)
    db.commit()


# Permanently remove all trashed notes belonging to the current user.
def empty_trash(db: Session, user: User) -> None:
    notes = list_trashed_notes(db, user)

    for note in notes:
        db.delete(note)

    db.commit()
