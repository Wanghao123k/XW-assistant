from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import DeclarativeBase

from backend.core.config import DATABASE_URL


class Base(DeclarativeBase):
    pass


def create_db_engine() -> Engine:
    if not DATABASE_URL:
        raise RuntimeError("请在环境变量中设置 DATABASE_URL")
    return create_engine(DATABASE_URL, pool_pre_ping=True)
