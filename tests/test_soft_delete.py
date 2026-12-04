
import uuid

import pytest

from app.core.deps import get_current_user
from app.main import app
from app.models.user import User


# Create two different users for ownership tests.
@pytest.fixture
def users(db_session):
    unique_id = uuid.uuid4().hex

    user_a = User(
        email=f"user_a_{unique_id}@example.com",
        name="User A",
        hashed_password="test_password",
        is_active=True,
    )

    user_b = User(
        email=f"user_b_{unique_id}@example.com",
        name="User B",
        hashed_password="test_password",
        is_active=True,
    )

    db_session.add_all([user_a, user_b])
    db_session.commit()
    db_session.refresh(user_a)
    db_session.refresh(user_b)

    return user_a, user_b


# Simulate a logged-in user without needing a real JWT.
@pytest.fixture
def login_as():
    def set_user(user):
        app.dependency_overrides[get_current_user] = lambda: user

    return set_user


# Create a note through the API.
def create_note(client, title="Test note"):
    response = client.post(
        "/notes",
        json={
            "title": title,
            "content": "Testing soft delete",
            "is_pinned": False,
        },
    )

    assert response.status_code == 201
    return response.json()


def test_soft_delete_hides_note(client, users, login_as):
    user_a, _ = users
    login_as(user_a)

    note = create_note(client)

    response = client.delete(f"/notes/{note['id']}")
    assert response.status_code == 204

    # Deleted notes must not appear in the active list.
    response = client.get("/notes")
    assert response.status_code == 200
    assert note["id"] not in [n["id"] for n in response.json()]

    # Deleted notes must not be accessible directly.
    response = client.get(f"/notes/{note['id']}")
    assert response.status_code == 404

    # Deleted notes cannot be updated.
    response = client.patch(
        f"/notes/{note['id']}",
        json={"title": "Changed title"},
    )
    assert response.status_code == 404

    # Deleting the same note again returns 404.
    response = client.delete(f"/notes/{note['id']}")
    assert response.status_code == 404


def test_trash_contains_deleted_note(client, users, login_as):
    user_a, _ = users
    login_as(user_a)

    note = create_note(client)

    assert client.delete(f"/notes/{note['id']}").status_code == 204

    response = client.get("/notes/trash")
    assert response.status_code == 200

    trashed = response.json()
    matching = [n for n in trashed if n["id"] == note["id"]]

    assert len(matching) == 1
    assert matching[0]["deleted_at"] is not None


def test_restore_note(client, users, login_as):
    user_a, _ = users
    login_as(user_a)

    note = create_note(client)

    # An active note cannot be restored.
    response = client.post(f"/notes/{note['id']}/restore")
    assert response.status_code == 409

    assert client.delete(f"/notes/{note['id']}").status_code == 204

    # Restore the deleted note.
    response = client.post(f"/notes/{note['id']}/restore")
    assert response.status_code == 200
    assert response.json()["deleted_at"] is None

    # The restored note is visible again.
    response = client.get(f"/notes/{note['id']}")
    assert response.status_code == 200

    response = client.get("/notes/trash")
    assert note["id"] not in [n["id"] for n in response.json()]


def test_permanent_delete(client, users, login_as):
    user_a, _ = users
    login_as(user_a)

    note = create_note(client)

    # Active notes must not be permanently deleted.
    response = client.delete(f"/notes/{note['id']}/permanent")
    assert response.status_code == 409

    assert client.delete(f"/notes/{note['id']}").status_code == 204

    # Permanently delete the trashed note.
    response = client.delete(f"/notes/{note['id']}/permanent")
    assert response.status_code == 204

    # It should no longer exist, even in trash.
    assert client.get(f"/notes/{note['id']}").status_code == 404
    assert client.post(f"/notes/{note['id']}/restore").status_code == 404
    assert client.delete(f"/notes/{note['id']}/permanent").status_code == 404


def test_other_user_cannot_access_note(client, users, login_as):
    user_a, user_b = users

    login_as(user_a)
    note = create_note(client)

    # User B cannot access or modify User A's active note.
    login_as(user_b)

    assert client.get(f"/notes/{note['id']}").status_code == 404

    response = client.patch(
        f"/notes/{note['id']}",
        json={"title": "Unauthorized change"},
    )
    assert response.status_code == 404

    assert client.delete(f"/notes/{note['id']}").status_code == 404

    # User A moves the note to trash.
    login_as(user_a)
    assert client.delete(f"/notes/{note['id']}").status_code == 204

    # User B must not see or manage User A's trash.
    login_as(user_b)

    response = client.get("/notes/trash")
    assert note["id"] not in [n["id"] for n in response.json()]

    assert client.post(f"/notes/{note['id']}/restore").status_code == 404
    assert client.delete(f"/notes/{note['id']}/permanent").status_code == 404


def test_empty_trash_only_deletes_own_notes(client, users, login_as):
    user_a, user_b = users

    login_as(user_a)
    note_a = create_note(client, "User A note")
    assert client.delete(f"/notes/{note_a['id']}").status_code == 204

    login_as(user_b)
    note_b = create_note(client, "User B note")
    assert client.delete(f"/notes/{note_b['id']}").status_code == 204

    # User A empties only their own trash.
    login_as(user_a)

    response = client.delete("/notes/trash")
    assert response.status_code == 204

    assert client.post(f"/notes/{note_a['id']}/restore").status_code == 404

    # User B's note must still be recoverable.
    login_as(user_b)

    response = client.post(f"/notes/{note_b['id']}/restore")
    assert response.status_code == 200
    assert response.json()["deleted_at"] is None
