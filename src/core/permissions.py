"""Central admin / user permission split.

This is the *only* place that decides who is an admin. Admin cogs must
not duplicate the check (no per-command ``_is_owner`` /
``_deny_if_not_owner`` helpers).

* **Admin** — a Discord user whose ID is in ``admin_ids`` in
  ``config.yaml``. Stored as a :class:`frozenset` for O(1) lookup and
  loaded lazily from :func:`src.core.config.load_settings` (cached), so
  importing this module never touches disk.
* **User** — everyone else, by default. User commands need *no* check
  at all; do not add an allowlist for them.

Security notes:

* ``default_member_permissions=administrator`` on a slash command is
  only a Discord-side *hint* for the client UI. It is **not** the
  security boundary — the runtime ``ADMIN_IDS`` check in
  :func:`deny_if_not_admin` / :func:`require_admin` is.
* Denial messages are generic on purpose: they never leak which IDs
  are admins, which config key failed, or any exception detail.
"""

from __future__ import annotations

import functools
import inspect
import logging
from collections.abc import Callable
from typing import Any

import nextcord

from src.core.config import load_settings

__all__ = [
    "ADMIN_IDS",
    "deny_if_not_admin",
    "get_admin_ids",
    "is_admin",
    "is_user",
    "require_admin",
]

log = logging.getLogger(__name__)

# Declared here, resolved lazily via __getattr__ below, so importing
# this module never touches disk. The value is a frozenset[int].
ADMIN_IDS: frozenset[int]


def get_admin_ids() -> frozenset[int]:
    """Return the admin IDs from settings (cached via ``load_settings``)."""
    return load_settings().admin_ids


def is_admin(user_id: int) -> bool:
    """Return ``True`` when ``user_id`` is an admin (O(1) lookup)."""
    return user_id in get_admin_ids()


def is_user(user_id: int) -> bool:
    """Return ``True`` for any user.

    Every Discord user is a user by default, so user commands need no
    permission check. The argument is kept so call sites read
    symmetrically with :func:`is_admin`; it is intentionally unused.
    """
    return True


async def deny_if_not_admin(interaction: nextcord.Interaction) -> bool:
    """Send a generic ephemeral denial and return ``True`` if not admin.

    Returns ``False`` when the caller *is* an admin (the caller may
    proceed). The denial never reveals why the check failed.
    """
    if is_admin(interaction.user.id):
        return False
    log.warning("Denied admin command for user_id=%s", interaction.user.id)
    message = "❌ You're not allowed to use this command."
    try:
        if interaction.response.is_done():
            await interaction.followup.send(message, ephemeral=True)
        else:
            await interaction.response.send_message(message, ephemeral=True)
    except nextcord.HTTPException:
        log.exception("Failed to send admin denial message")
    return True


def require_admin[**P, T](func: Callable[P, T]) -> Callable[P, T]:
    """Decorate a cog slash-command method so only admins can run it.

    The decorated method must take ``(self, interaction, ...)``.
    Apply this decorator *innermost* (closest to ``def``), below the
    ``@slash_command`` / ``@subcommand`` decorator, e.g.::

        @extensions_group.subcommand(name="load", description="Load …")
        @require_admin
        async def load_command(self, interaction, extension: str): ...

    The original signature is preserved via ``__signature__`` so
    nextcord can still discover the command's parameters from it.
    """

    @functools.wraps(func)
    async def wrapper(*args: P.args, **kwargs: P.kwargs) -> Any:
        # Cog methods are (self, interaction, ...); interaction is the
        # first argument after self.
        interaction = args[1] if len(args) >= 2 else kwargs.get("interaction")
        if not isinstance(interaction, nextcord.Interaction):
            msg = "require_admin expects (self, interaction, ...) as its first args"
            raise TypeError(msg)
        if await deny_if_not_admin(interaction):
            return None
        return await func(*args, **kwargs)

    # Preserve the signature for nextcord's parameter introspection.
    wrapper.__signature__ = inspect.signature(func)  # type: ignore[attr-defined]
    return wrapper  # type: ignore[return-value]


# Lazy backward-compatible name: resolved on first access, never at import.
def __getattr__(name: str) -> Any:
    if name == "ADMIN_IDS":
        return get_admin_ids()
    msg = f"module {__name__!r} has no attribute {name!r}"
    raise AttributeError(msg)


def __dir__() -> list[str]:
    return sorted(set(globals()) | {"ADMIN_IDS"})
