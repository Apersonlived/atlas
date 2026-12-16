"""Set or reset an account password from the command line.

Usage (from `backend/`):
    .\\.venv\\Scripts\\python.exe -m app.cli.password owner@atlas.local

The password is prompted for, never passed as an argument, so it does not end
up in shell history. Existing sessions for the account are signed out.
"""

import argparse
import asyncio
import getpass
import sys

from sqlalchemy.exc import SQLAlchemyError

from app.core.loop import install_selector_policy
from app.core.security import normalize_email, validate_password
from app.db.session import get_sessionmaker
from app.services.auth import set_password


async def _run(email: str, password: str) -> bool:
    async with get_sessionmaker()() as session:
        return await set_password(session, email, password)


def _prompt_password() -> str:
    first = getpass.getpass("New password: ")
    second = getpass.getpass("Repeat password: ")
    if first != second:
        print("Passwords do not match.", file=sys.stderr)
        raise SystemExit(1)
    try:
        validate_password(first)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        raise SystemExit(1) from exc
    return first


def main() -> None:
    parser = argparse.ArgumentParser(description="Set an ATLAS account password.")
    parser.add_argument("email", nargs="?", help="Account email")
    args = parser.parse_args()

    email = normalize_email(args.email or input("Account email: "))
    password = _prompt_password()

    install_selector_policy()
    try:
        updated = asyncio.run(_run(email, password))
    except SQLAlchemyError as exc:
        print(
            "Password reset failed: database error "
            f"({exc.__class__.__name__}). Check DATABASE_URL and migrations.",
            file=sys.stderr,
        )
        raise SystemExit(1) from exc

    if not updated:
        print(f"No account exists for {email}.", file=sys.stderr)
        raise SystemExit(1)

    print(f"Password updated for {email}. Existing sessions were signed out.")


if __name__ == "__main__":
    main()
