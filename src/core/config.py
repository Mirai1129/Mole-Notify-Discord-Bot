from __future__ import annotations

import os
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Any, Literal

import yaml
from dotenv import load_dotenv

__all__ = [
    "Settings",
    "load_settings",
]

_ROOT_DIR = Path(__file__).resolve().parent.parent.parent
_DEFAULT_CONFIG_PATH = _ROOT_DIR / "config.yaml"
_DEFAULT_ENV_PATH = _ROOT_DIR / ".env"

_Mode = Literal["prod", "beta"]

_TOKEN_ENV_VARS: dict[_Mode, str] = {
    "prod": "DISCORD_BOT_TOKEN_PROD",
    "beta": "DISCORD_BOT_TOKEN_BETA",
}


@dataclass(frozen=True, slots=True)
class Settings:
    mode: _Mode
    token_env_var: str
    admin_ids: frozenset[int]
    guild_ids: tuple[int, ...]
    voice_event_channel_id: int
    discord_bot_token: str = field(repr=False)

    @property
    def has_token(self) -> bool:
        return bool(self.discord_bot_token)

    @property
    def is_beta(self) -> bool:
        return self.mode == "beta"

    @property
    def is_prod(self) -> bool:
        return self.mode == "prod"


def _validate_id_list(value: Any, *, field: str) -> tuple[int, ...]:
    if not isinstance(value, list):
        msg = f"{field} must be a list of positive integers"
        raise ValueError(msg)
    ids: list[int] = []
    seen: set[int] = set()
    for item in value:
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


def _parse_mode() -> _Mode:
    raw = (os.getenv("ENV_MODE") or os.getenv("MODE") or "prod").strip().lower()
    if raw not in ("prod", "beta"):
        msg = f"Invalid ENV_MODE: {raw!r}, expected 'prod' or 'beta'"
        raise ValueError(msg)
    return "prod" if raw == "prod" else "beta"


def _select_section(raw: dict[str, Any], *, mode: _Mode, path: Path) -> dict[str, Any]:
    if "prod" in raw or "beta" in raw:
        section = raw.get(mode)
        if not isinstance(section, dict):
            msg = f"Config for mode {mode!r} is missing in {path}"
            raise ValueError(msg)
        return section
    return raw


@lru_cache(maxsize=1)
def load_settings(
    config_path: Path | str | None = None,
    env_path: Path | str | None = None,
) -> Settings:
    resolved_config = Path(config_path) if config_path else _DEFAULT_CONFIG_PATH
    resolved_env = Path(env_path) if env_path else _DEFAULT_ENV_PATH
    load_dotenv(resolved_env)

    mode = _parse_mode()
    raw = _load_config_file(resolved_config)
    section = _select_section(raw, mode=mode, path=resolved_config)

    admin_ids = _validate_id_list(section.get("admin_ids", []), field="admin_ids")
    guild_ids = _validate_id_list(section.get("guild_ids", []), field="guild_ids")

    channels = section.get("channels")
    if not isinstance(channels, dict):
        msg = "channels must be a mapping with voice_event_channel_id"
        raise ValueError(msg)
    voice_event_channel_id = _validate_positive_int(
        channels.get("voice_event_channel_id"),
        field="channels.voice_event_channel_id",
    )

    token_env_var = _TOKEN_ENV_VARS[mode]
    token = os.getenv(token_env_var)
    if not token and mode == "prod":
        # Beta never falls back, so it can't start the production bot by mistake.
        token = os.getenv("DISCORD_BOT_TOKEN")

    return Settings(
        mode=mode,
        token_env_var=token_env_var,
        admin_ids=frozenset(admin_ids),
        guild_ids=guild_ids,
        voice_event_channel_id=voice_event_channel_id,
        discord_bot_token=(token or "").strip(),
    )


_COMPAT_NAMES = {
    "ADMIN_IDS",
    "GUILD_IDS",
    "MODE",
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
        "MODE": settings.mode,
        "VOICE_EVENT_CHANNEL_ID": settings.voice_event_channel_id,
        "DISCORD_BOT_TOKEN": settings.discord_bot_token,
    }[name]


def __dir__() -> list[str]:
    return sorted(set(globals()) | _COMPAT_NAMES)
