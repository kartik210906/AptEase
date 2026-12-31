"""Interactive local setup for platform administrators."""

from __future__ import annotations

import argparse
import getpass

from sqlalchemy import select

from .database import SessionLocal
from .main import password_hasher
from .models import Role, User, UserRole, utcnow


def create_super_admin() -> None:
    name = input("Super Admin name: ").strip()
    email = input("Super Admin email: ").strip().lower()
    password = getpass.getpass("Password (minimum 8 characters): ")
    confirmation = getpass.getpass("Confirm password: ")
    if len(name) < 2 or "@" not in email or len(password) < 8 or password != confirmation:
        raise SystemExit("Enter a valid name/email and matching password of at least 8 characters.")
    with SessionLocal() as db:
        if db.scalar(select(User.id).where(User.email == email)) is not None:
            raise SystemExit("An account with this email already exists.")
        user = User(name=name, email=email, password_hash=password_hasher.hash(password), created_at=utcnow())
        db.add(user)
        db.flush()
        db.add(UserRole(user_id=user.id, role_code="super_admin"))
        db.commit()
    print("Super Admin account created. Sign in at /auth/super_admin.")


def main() -> None:
    parser = argparse.ArgumentParser(prog="python -m backend.cli")
    parser.add_argument("command", choices=["create-super-admin"])
    args = parser.parse_args()
    if args.command == "create-super-admin":
        create_super_admin()


if __name__ == "__main__":
    main()
