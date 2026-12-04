# Soft Delete for Notes

## Overview

This feature adds a trash system to the Notes API. Deleting a note no longer immediately removes it from the database. Instead, the note receives a UTC deletion timestamp in the `deleted_at` column.

## Database Changes

Added a nullable, indexed `deleted_at` column to the `notes` table using an Alembic migration. The migration supports both upgrade and downgrade operations.

## API Behavior

- `DELETE /notes/{id}` — Moves an active note to trash.
- `GET /notes` — Returns only active notes.
- `GET /notes/trash` — Lists the current user's deleted notes, newest first.
- `POST /notes/{id}/restore` — Restores a deleted note.
- `DELETE /notes/{id}/permanent` — Permanently removes a trashed note.
- `DELETE /notes/trash` — Permanently removes all notes in the current user's trash.

Deleted notes are excluded from normal read and update operations. All endpoints enforce note ownership. Missing or inaccessible notes return HTTP 404, while invalid restore or permanent-delete operations on active notes return HTTP 409.

## Testing

Automated tests use the separate `notes_test` database and cover soft deletion, trash listing, restoration, permanent deletion, repeated deletion, ownership isolation, and bulk trash removal.

Run tests with:

```bash
python -m pytest tests/test_soft_delete.py -v
```

All six tests passed.