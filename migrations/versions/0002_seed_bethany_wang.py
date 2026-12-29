"""Seed bethany_wang user account."""

import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None

BETHANY_USERNAME = "bethany_wang"
BETHANY_DISPLAY_NAME = "bethany_wang"
BETHANY_PASSWORD_HASH = (
    "$argon2id$v=19$m=65536,t=3,p=4$"
    "3nUKS1g/4TNjNUsSEvCDXA$"
    "u4VO1DbYnPIhD12iTssJaygjNzFN1MYA+S/zmelpMtI"
)


def upgrade() -> None:
    op.execute(
        sa.text(
            """
            INSERT INTO users (username, display_name, password_hash)
            VALUES (:username, :display_name, :password_hash)
            ON CONFLICT (username) DO UPDATE
            SET password_hash = EXCLUDED.password_hash
            """
        ).bindparams(
            username=BETHANY_USERNAME,
            display_name=BETHANY_DISPLAY_NAME,
            password_hash=BETHANY_PASSWORD_HASH,
        )
    )


def downgrade() -> None:
    op.execute(
        sa.text("DELETE FROM users WHERE username = :username").bindparams(
            username=BETHANY_USERNAME
        )
    )
