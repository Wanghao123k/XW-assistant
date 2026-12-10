import argparse
from getpass import getpass

from pydantic import ValidationError
from sqlalchemy.orm import Session

from backend.core.db import create_db_engine
from backend.users.schemas import UserCreate
from backend.users.service import UsernameTaken, create_user


def main() -> None:
    parser = argparse.ArgumentParser(description="创建一个登录账号")
    parser.add_argument("username")
    parser.add_argument("--display-name", required=True)
    args = parser.parse_args()

    password = getpass("初始密码（至少 12 个字符）: ")
    if password != getpass("确认初始密码: "):
        raise SystemExit("两次输入的密码不一致")
    try:
        data = UserCreate(
            username=args.username, display_name=args.display_name, password=password
        )
    except ValidationError as exc:
        for error in exc.errors(include_input=False, include_url=False):
            print(f"{error['loc'][0]}: {error['msg']}")
        raise SystemExit(2) from None

    engine = create_db_engine()
    try:
        with Session(engine, expire_on_commit=False) as db:
            try:
                user = create_user(db, data)
            except UsernameTaken:
                raise SystemExit("用户名已存在") from None
            print(f"已创建用户 {user.username}（ID {user.id}）")
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
