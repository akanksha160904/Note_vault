
from fastapi import APIRouter, status

from app.core.deps import CurrentUser
from app.database import SessionDep
from app.schemas import NoteCreate, NoteRead, NoteUpdate
from app.services import note_service


router = APIRouter(prefix="/notes", tags=["notes"])


# List active notes.
@router.get("", response_model=list[NoteRead])
def list_notes(db: SessionDep, user: CurrentUser):
    return note_service.list_notes(db, user)


# Create a note.
@router.post("", response_model=NoteRead, status_code=status.HTTP_201_CREATED)
def create_note(payload: NoteCreate, db: SessionDep, user: CurrentUser):
    return note_service.create_note(db, user, payload)


# List trashed notes.
# Keep this route above /{note_id}.
@router.get("/trash", response_model=list[NoteRead])
def list_trash(db: SessionDep, user: CurrentUser):
    return note_service.list_trashed_notes(db, user)


# Permanently remove all of the current user's trashed notes.
@router.delete("/trash", status_code=status.HTTP_204_NO_CONTENT)
def empty_trash(db: SessionDep, user: CurrentUser):
    note_service.empty_trash(db, user)


# Get an active note.
@router.get("/{note_id}", response_model=NoteRead)
def get_note(note_id: int, db: SessionDep, user: CurrentUser):
    return note_service.get_owned_note(db, user, note_id)


# Update an active note.
@router.patch("/{note_id}", response_model=NoteRead)
def update_note(
    note_id: int,
    payload: NoteUpdate,
    db: SessionDep,
    user: CurrentUser,
):
    return note_service.update_note(db, user, note_id, payload)


# Soft delete a note.
@router.delete("/{note_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_note(note_id: int, db: SessionDep, user: CurrentUser):
    note_service.delete_note(db, user, note_id)


# Restore a trashed note.
@router.post("/{note_id}/restore", response_model=NoteRead)
def restore_note(note_id: int, db: SessionDep, user: CurrentUser):
    return note_service.restore_note(db, user, note_id)


# Permanently delete an individual trashed note.
@router.delete(
    "/{note_id}/permanent",
    status_code=status.HTTP_204_NO_CONTENT,
)
def permanently_delete_note(
    note_id: int,
    db: SessionDep,
    user: CurrentUser,
):
    note_service.permanently_delete_note(db, user, note_id)
