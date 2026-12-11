from __future__ import annotations

import sys

import nextcord
from nextcord.ext import commands

from src.core.config import load_settings
from src.log import get_logger, setup_logging
from src.utils.extensions import walk_extensions

__all__ = ["create_bot", "load_extensions", "main"]

log = get_logger(__name__)


def _build_intents() -> nextcord.Intents:
    return nextcord.Intents(guilds=True, voice_states=True)


def create_bot() -> commands.Bot:
    bot = commands.Bot(intents=_build_intents())

    @bot.event
    async def on_ready() -> None:
        log.info("%s has connected to Discord!", bot.user)

    return bot


def load_extensions(bot: commands.Bot) -> None:
    for extension in walk_extensions():
        try:
            bot.load_extension(extension)
            log.info("Loaded extension: %s", extension)
        except commands.ExtensionError:
            log.exception("Failed to load extension: %s", extension)


def main() -> int:
    setup_logging()
    settings = load_settings()
    log.info("Starting in %s mode", settings.mode)
    if not settings.has_token:
        log.error(
            "%s is not set for mode %s. Set it in .env and try again.",
            settings.token_env_var,
            settings.mode,
        )
        return 2

    bot = create_bot()
    load_extensions(bot)
    bot.run(settings.discord_bot_token)
    return 0


if __name__ == "__main__":
    sys.exit(main())
