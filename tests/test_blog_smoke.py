import pytest

from app import create_app, db
from app.config import Config
from app.models import Post, User


class TestConfig(Config):
    TESTING = True
    WTF_CSRF_ENABLED = False
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"


@pytest.fixture()
def app():
    application = create_app(TestConfig)
    yield application
    with application.app_context():
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()


def register_and_login(client, username: str, email: str, password: str = "StrongPass123!"):
    res = client.post(
        "/auth/register",
        data={
            "username": username,
            "email": email,
            "password": password,
            "confirm_password": password,
        },
        follow_redirects=True,
    )
    assert res.status_code == 200
    return res


def test_register_logout_and_login(client):
    register_and_login(client, "alice", "alice@example.com")

    res = client.post("/auth/logout", follow_redirects=True)
    assert res.status_code == 200
    assert b"Log In" in res.data

    res = client.post(
        "/auth/login",
        data={"email": "alice@example.com", "password": "StrongPass123!"},
        follow_redirects=True,
    )
    assert res.status_code == 200
    assert b"alice" in res.data


def test_guest_cannot_create_post(client):
    res = client.post(
        "/posts/new",
        data={"title": "Guest Post", "content": "Should redirect to login."},
        follow_redirects=False,
    )
    assert res.status_code == 302
    assert "/auth/login" in res.headers["Location"]


def test_post_crud_and_owner_authorization(app, client):
    # Alice creates a post
    register_and_login(client, "alice", "alice@example.com")
    res = client.post(
        "/posts/new",
        data={"title": "Alice First Post", "content": "Hello from Alice's blog."},
        follow_redirects=True,
    )
    assert res.status_code == 200
    assert b"Alice First Post" in res.data

    with app.app_context():
        post = Post.query.filter_by(title="Alice First Post").first()
        assert post is not None
        post_id = post.id

    # Log out Alice and register Bob
    client.post("/auth/logout", follow_redirects=True)
    register_and_login(client, "bob", "bob@example.com")

    # Bob cannot edit or delete Alice's post (403 Forbidden)
    res_edit = client.post(
        f"/posts/{post_id}/edit",
        data={"title": "Hijacked", "content": "Bob should not be allowed."},
    )
    assert res_edit.status_code == 403

    res_delete = client.post(f"/posts/{post_id}/delete")
    assert res_delete.status_code == 403

    # Log back in as Alice and edit/delete
    client.post("/auth/logout", follow_redirects=True)
    client.post(
        "/auth/login",
        data={"email": "alice@example.com", "password": "StrongPass123!"},
        follow_redirects=True,
    )

    res_update = client.post(
        f"/posts/{post_id}/edit",
        data={"title": "Alice Updated Post", "content": "Updated content from Alice."},
        follow_redirects=True,
    )
    assert res_update.status_code == 200

    with app.app_context():
        updated = db.session.get(Post, post_id)
        assert updated.title == "Alice Updated Post"
        assert updated.content == "Updated content from Alice."

    assert b"Alice Updated Post" in res_update.data

    res_del = client.post(f"/posts/{post_id}/delete", follow_redirects=True)
    assert res_del.status_code == 200
    with app.app_context():
        assert db.session.get(Post, post_id) is None
        assert User.query.count() == 2