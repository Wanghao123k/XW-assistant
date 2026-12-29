from datetime import datetime

from sqlalchemy import DateTime, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from backend.core.db import Base
from backend.modules.yearly_scrapbook.access import allowed_modules_for_username

USERNAME_CONSTRAINT = "uq_users_username"


class User(Base):
    __tablename__ = "users"
    __table_args__ = (UniqueConstraint("username", name=USERNAME_CONSTRAINT),)

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(32))
    display_name: Mapped[str] = mapped_column(String(80))
    password_hash: Mapped[str] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    @property
    def modules(self) -> list[str]:
        return allowed_modules_for_username(self.username)
