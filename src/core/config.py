"""Application settings.

Settings are loaded lazily (nothing is read at import time) and cached,
so importing this module never crashes the process when ``config.yaml``
or ``.env`` is missing. Call :func:`load_settings` explicitly at startup;
:func:`main` in ``src.main`` is the place that turns a missing token into
a clean ``exit(2)`` instead of an unhandled exception.

The token is stored stripped and is never logged. There is no mutable
``CONFIG`` dict export: callers should use the frozen :class:`Settings`
object (or the lazy module-level names below for compatibility).
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv

__all__ = [
    "Settings",
    "load_settings",
]

_ROOT_DIR = Path(__file__).resolve().parent.parent.parent
_DEFAULT_CONFIG_PATH = _ROOT_DIR / "config.yaml"
_DEFAULT_ENV_PATH = _ROOT_DIR / ".env"


@dataclass(frozen=True, slots=True)
class Settings:
    """Immutable, validated bot settings."""

    admin_ids: frozenset[int]
    guild_ids: tuple[int, ...]
    voice_event_channel_id: int
    discord_bot_token: str

    @property
    def has_token(self) -> bool:
        """Whether a non-empty bot token was configured."""
        return bool(self.discord_bot_token)


def _validate_id_list(value: Any, *, field: str) -> tuple[int, ...]:
    """Validate a list of unique positive Discord snowflake IDs."""
    if not isinstance(value, list):
        msg = f"{field} must be a list of positive integers"
        raise ValueError(msg)
    ids: list[int] = []
    seen: set[int] = set()
    for item in value:
        # bool is a subclass of int; reject it explicitly.
        if isinstance(item, bool) or not isinstance(item, int) or item <= 0:
            msg = f"{field} must contain only positive integers, got {item!r}"
            raise ValueError(msg)
        if item in seen:
            msg = f"{field} must not contain duplicates, got {item!r} twice"
            raise ValueError(msg)
        seen.add(item)
        ids.append(item)
    return tuple(ids)


def _validate_positive_int(value: Any, *, field: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        msg = f"{field} must be a positive integer, got {value!r}"
        raise ValueError(msg)
    return value


def _load_config_file(path: Path) -> dict[str, Any]:
    if not path.is_file():
        msg = f"Config file not found: {path} (copy config-example.yaml to config.yaml)"
        raise FileNotFoundError(msg)
    with path.open("r", encoding="utf-8") as stream:
        data = yaml.safe_load(stream)
    if data is None:
        return {}
    if not isinstance(data, dict):
        msg = f"Config file must contain a mapping, got {type(data).__name__}"
        raise ValueError(msg)
    return data


@lru_cache(maxsize=1)
def load_settings(
    config_path: Path | str | None = None,
    env_path: Path | str | None = None,
) -> Settings:
    """Load and validate settings, caching the result.

    The token is *not* validated as non-empty here on purpose: startup
    code (:func:`main`) reports a missing token with a log message and
    ``exit(2)`` instead of raising at import / load time. Use
    :attr:`Settings.has_token` to check it.
    """
    resolved_config = Path(config_path) if config_path else _DEFAULT_CONFIG_PATH
    resolved_env = Path(env_path) if env_path else _DEFAULT_ENV_PATH
    load_dotenv(resolved_env)

    raw = _load_config_file(resolved_config)
    admin_ids = _validate_id_list(raw.get("admin_ids", []), field="admin_ids")
    guild_ids = _validate_id_list(raw.get("guild_ids", []), field="guild_ids")

    channels = raw.get("channels")
    if not isinstance(channels, dict):
        msg = "channels must be a mapping with voice_event_channel_id"
        raise ValueError(msg)
    voice_event_channel_id = _validate_positive_int(
        channels.get("voice_event_channel_id"),
        field="channels.voice_event_channel_id",
    )

    token = (os.getenv("DISCORD_BOT_TOKEN") or "").strip()

    return Settings(
        admin_ids=frozenset(admin_ids),
        guild_ids=guild_ids,
        voice_event_channel_id=voice_event_channel_id,
        discord_bot_token=token,
    )


# --- Backward-compatible lazy names -------------------------------------
# These are resolved through module __getattr__ so importing this module
# stays side-effect free. Prefer load_settings() in new code.

_COMPAT_NAMES = {
    "ADMIN_IDS",
    "GUILD_IDS",
    "VOICE_EVENT_CHANNEL_ID",
    "DISCORD_BOT_TOKEN",
}


def __getattr__(name: str) -> Any:
    if name not in _COMPAT_NAMES:
        msg = f"module {__name__!r} has no attribute {name!r}"
        raise AttributeError(msg)
    settings = load_settings()
    return {
        "ADMIN_IDS": settings.admin_ids,
        "GUILD_IDS": settings.guild_ids,
        "VOICE_EVENT_CHANNEL_ID": settings.voice_event_channel_id,
        "DISCORD_BOT_TOKEN": settings.discord_bot_token,
    }[name]


def __dir__() -> list[str]:
    return sorted(set(globals()) | _COMPAT_NAMES)
