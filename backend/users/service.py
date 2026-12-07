from pwdlib import PasswordHash
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.users.models import USERNAME_CONSTRAINT, User
from backend.users.schemas import LoginIn, UserCreate

password_hasher = PasswordHash.recommended()
dummy_hash = password_hasher.hash("dummy-password-for-missing-users")


class UsernameTaken(Exception):
    pass


def create_user(db: Session, data: UserCreate) -> User:
    user = User(
        username=data.username,
        display_name=data.display_name,
        password_hash=password_hasher.hash(data.password.get_secret_value()),
    )
    try:
        with db.begin():
            db.add(user)
    except IntegrityError as exc:
        constraint = getattr(getattr(exc.orig, "diag", None), "constraint_name", None)
        if constraint == USERNAME_CONSTRAINT:
            raise UsernameTaken from exc
        raise
    return user


def authenticate(db: Session, data: LoginIn) -> User | None:
    with db.begin():
        user = db.scalar(select(User).where(User.username == data.username))

    password_hash = user.password_hash if user is not None else dummy_hash
    if not password_hasher.verify(data.password.get_secret_value(), password_hash):
        return None
    return user
