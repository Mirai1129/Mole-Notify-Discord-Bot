"""Bot entry point.

Nothing runs at import time: :func:`create_bot` builds the bot and
:func:`main` starts it. A missing token is a clean ``exit(2)`` with a
log message, not an unhandled exception.
"""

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
    """Least-privilege intents: only what the bot actually uses.

    * ``guilds`` — slash commands and guild context.
    * ``voice_states`` — ``on_voice_state_update`` notices.

    Previously ``Intents.all()`` requested every privileged intent
    (members, presences, message content, …) that this bot never uses.
    """
    return nextcord.Intents(guilds=True, voice_states=True)


def create_bot() -> commands.Bot:
    """Create the bot and register its ready handler."""
    bot = commands.Bot(intents=_build_intents())

    @bot.event
    async def on_ready() -> None:
        log.info("%s has connected to Discord!", bot.user)

    return bot


def load_extensions(bot: commands.Bot) -> None:
    """Load every extension discovered under src/, isolating failures."""
    for extension in walk_extensions():
        try:
            bot.load_extension(extension)
            log.info("Loaded extension: %s", extension)
        except commands.ExtensionError:
            log.exception("Failed to load extension: %s", extension)


def main() -> int:
    """Set up logging, load extensions, and run the bot.

    Returns ``2`` when no bot token is configured.
    """
    setup_logging()
    settings = load_settings()
    if not settings.has_token:
        log.error("DISCORD_BOT_TOKEN is not set. Set it in .env and try again.")
        return 2

    bot = create_bot()
    load_extensions(bot)
    bot.run(settings.discord_bot_token)
    return 0


if __name__ == "__main__":
    sys.exit(main())
