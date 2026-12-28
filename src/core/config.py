import os
from dataclasses import dataclass, field
from functools import cache
from pathlib import Path

import yaml
from dotenv import load_dotenv

ROOT = Path(__file__).parents[2]


@dataclass(frozen=True)
class Settings:
    mode: str
    admin_ids: list[int]
    guild_ids: list[int]
    voice_event_channel_id: int
    token: str = field(repr=False)


def _is_id(value: object) -> bool:
    return type(value) is int and value > 0


@cache
def load_settings() -> Settings:
    """Read .env and config.yaml once and check them."""
    load_dotenv(ROOT / ".env")
    mode = (os.getenv("ENV_MODE") or "prod").strip().lower()
    if mode not in ("prod", "beta"):
        raise ValueError(f"ENV_MODE must be 'prod' or 'beta', not {mode!r}")

    config = yaml.safe_load((ROOT / "config.yaml").read_text(encoding="utf-8")) or {}
    if "prod" in config or "beta" in config:
        config = config.get(mode) or {}

    for key in ("admin_ids", "guild_ids"):
        ids = config.get(key, [])
        if not isinstance(ids, list) or not all(map(_is_id, ids)):
            raise ValueError(f"{key} in config.yaml ({mode}) must be a list of IDs")

    channel_id = (config.get("channels") or {}).get("voice_event_channel_id")
    if not _is_id(channel_id):
        raise ValueError(
            f"voice_event_channel_id in config.yaml ({mode}) must be an ID"
        )

    token = os.getenv(f"DISCORD_BOT_TOKEN_{mode.upper()}")
    if not token and mode == "prod":
        # Beta has no fallback, so it can't start the production bot by mistake.
        token = os.getenv("DISCORD_BOT_TOKEN")

    return Settings(
        mode=mode,
        admin_ids=config.get("admin_ids", []),
        guild_ids=config.get("guild_ids", []),
        voice_event_channel_id=channel_id,
        token=(token or "").strip(),
    )
