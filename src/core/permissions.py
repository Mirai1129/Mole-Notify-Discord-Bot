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

ADMIN_IDS: frozenset[int]


def get_admin_ids() -> frozenset[int]:
    return load_settings().admin_ids


def is_admin(user_id: int) -> bool:
    return user_id in get_admin_ids()


def is_user(user_id: int) -> bool:
    return True


async def deny_if_not_admin(interaction: nextcord.Interaction) -> bool:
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

    @functools.wraps(func)
    async def wrapper(*args: P.args, **kwargs: P.kwargs) -> Any:
        interaction = args[1] if len(args) >= 2 else kwargs.get("interaction")
        if not isinstance(interaction, nextcord.Interaction):
            msg = "require_admin expects (self, interaction, ...) as its first args"
            raise TypeError(msg)
        if await deny_if_not_admin(interaction):
            return None
        return await func(*args, **kwargs)

    wrapper.__signature__ = inspect.signature(func)
    return wrapper


def __getattr__(name: str) -> Any:
    if name == "ADMIN_IDS":
        return get_admin_ids()
    msg = f"module {__name__!r} has no attribute {name!r}"
    raise AttributeError(msg)


def __dir__() -> list[str]:
    return sorted(set(globals()) | {"ADMIN_IDS"})
