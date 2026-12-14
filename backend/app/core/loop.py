"""Event-loop selection helpers.

psycopg 3's async support requires a selector-based event loop and cannot run
on Windows' ``ProactorEventLoop``. Uvicorn defaults to Proactor on Windows, and
``asyncio.run`` follows the process policy, so each entry point selects a
selector loop explicitly.
"""

import asyncio
import sys
import warnings


def selector_loop_factory() -> asyncio.AbstractEventLoop:
    """Return a selector loop for Uvicorn's ``--loop`` option."""

    return asyncio.SelectorEventLoop()


def install_selector_policy() -> None:
    """Install a selector policy before ``asyncio.run`` on Windows.

    Linux already defaults to a selector loop, so this is a no-op there.
    """

    if sys.platform != "win32":
        return

    with warnings.catch_warnings():
        # The policy class is deprecated in Python 3.14 but remains the only
        # public way to change the default loop before 3.16.
        warnings.simplefilter("ignore", DeprecationWarning)
        policy = getattr(asyncio, "WindowsSelectorEventLoopPolicy", None)
        if policy is None:
            return
        asyncio.set_event_loop_policy(policy())
