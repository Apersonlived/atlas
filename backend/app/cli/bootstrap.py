"""Create or confirm the Milestone 1 bootstrap account.

Usage (from `backend/`):
    .\\.venv\\Scripts\\python.exe -m app.cli.bootstrap
"""

import asyncio
import sys

from sqlalchemy.exc import SQLAlchemyError

from app.core.config import get_settings
from app.core.loop import install_selector_policy
from app.db.session import get_sessionmaker
from app.services.bootstrap import ensure_bootstrap_user


async def _run() -> int:
    settings = get_settings()
    session_factory = get_sessionmaker()
    async with session_factory() as session:
        user = await ensure_bootstrap_user(session, settings.bootstrap_email)
    print(f"Bootstrap account ready: {user.email} (id={user.id})")
    return 0


def main() -> None:
    install_selector_policy()
    try:
        exit_code = asyncio.run(_run())
    except SQLAlchemyError as exc:
        print(
            "Bootstrap failed: database error "
            f"({exc.__class__.__name__}). Check DATABASE_URL and migrations.",
            file=sys.stderr,
        )
        raise SystemExit(1) from exc
    raise SystemExit(exit_code)


if __name__ == "__main__":
    main()
