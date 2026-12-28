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


@cache
def load_settings() -> Settings:
    """Read .env and config.yaml. The files are only read the first time."""
    load_dotenv(ROOT / ".env")
    mode = read_mode()
    config = read_config(mode)

    channels = config.get("channels")
    if not isinstance(channels, dict):
        raise ValueError("config.yaml needs channels with a voice_event_channel_id")

    return Settings(
        mode=mode,
        admin_ids=check_ids("admin_ids", config.get("admin_ids", [])),
        guild_ids=check_ids("guild_ids", config.get("guild_ids", [])),
        voice_event_channel_id=check_id(
            "voice_event_channel_id", channels.get("voice_event_channel_id")
        ),
        token=read_token(mode),
    )


def read_mode() -> str:
    """Return "prod" or "beta" from ENV_MODE. The default is "prod"."""
    mode = os.getenv("ENV_MODE") or "prod"
    mode = mode.strip().lower()
    if mode not in ("prod", "beta"):
        raise ValueError(f"ENV_MODE must be prod or beta, not {mode}")
    return mode


def read_token(mode: str) -> str:
    """Return the bot token for the mode, or an empty string if it isn't set."""
    if mode == "beta":
        # No fallback, so beta can't start the production bot by mistake.
        return os.getenv("DISCORD_BOT_TOKEN_BETA", "")
    return os.getenv("DISCORD_BOT_TOKEN_PROD") or os.getenv("DISCORD_BOT_TOKEN", "")


def read_config(mode: str) -> dict:
    """Return the settings for the mode from config.yaml."""
    with open(ROOT / "config.yaml", encoding="utf-8") as file:
        config = yaml.safe_load(file)

    if not isinstance(config, dict):
        raise ValueError("config.yaml is empty or not in the expected format")
    if "prod" not in config and "beta" not in config:
        # A file without sections holds the prod settings.
        config = {"prod": config}
    if not isinstance(config.get(mode), dict):
        raise ValueError(f"config.yaml has no settings for {mode}")
    return config[mode]


def check_id(name: str, value: object) -> int:
    """Return the value if it can be a Discord ID."""
    # Python counts True as the number 1, so rule out booleans first.
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ValueError(f"{name} in config.yaml must be a Discord ID, not {value}")
    return value


def check_ids(name: str, values: object) -> list[int]:
    """Return the values if they are a list of Discord IDs."""
    if not isinstance(values, list):
        raise ValueError(f"{name} in config.yaml must be a list of Discord IDs")
    return [check_id(name, value) for value in values]
