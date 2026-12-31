from pathlib import Path
import os
import tempfile

import pytest
from fastapi.testclient import TestClient

TEST_DB = Path(tempfile.gettempdir()) / f"aptease-auth-tests-{os.getpid()}.sqlite3"
TEST_DB.unlink(missing_ok=True)
os.environ["APTEASE_DB_PATH"] = str(TEST_DB)
os.environ["APTEASE_EXPOSE_RESET_TOKEN"] = "true"

from backend.main import app  # noqa: E402
from backend.database import SessionLocal, engine  # noqa: E402
from backend.models import Society, User, UserRole, utcnow  # noqa: E402
from backend.main import password_hasher  # noqa: E402


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as test_client:
        yield test_client
    engine.dispose()
    TEST_DB.unlink(missing_ok=True)


def create_super_admin(email: str = "platform@example.test") -> int:
    with SessionLocal() as db:
        user = User(name="Platform Admin", email=email, password_hash=password_hasher.hash("SafePassword123"), created_at=utcnow())
        db.add(user)
        db.flush()
        db.add(UserRole(user_id=user.id, role_code="super_admin"))
        db.commit()
        return user.id


def create_society(name: str, slug: str) -> int:
    with SessionLocal() as db:
        society = Society(name=name, slug=slug, created_at=utcnow())
        db.add(society)
        db.commit()
        return society.id
