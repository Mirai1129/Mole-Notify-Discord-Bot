import sys

import nextcord
from nextcord.ext import commands

from src.core.config import load_settings
from src.log import log
from src.utils.extensions import walk_extensions


def create_bot() -> commands.Bot:
    bot = commands.Bot(intents=nextcord.Intents(guilds=True, voice_states=True))

    @bot.event
    async def on_ready() -> None:
        log.info(f"{bot.user} has connected to Discord!")

    @bot.application_command_before_invoke
    async def log_command(interaction: nextcord.Interaction) -> None:
        user = f"{interaction.user} ({interaction.user.id})"
        # Direct messages have no channel name.
        name = getattr(interaction.channel, "name", "unknown")
        channel = f"#{name}({interaction.channel_id})"
        command = f"/{interaction.application_command.qualified_name}"
        log.info(f"{user} in {channel} used {command}")

    for extension in walk_extensions():
        try:
            bot.load_extension(extension)
            log.info(f"Loaded extension: {extension}")
        except commands.ExtensionError:
            log.exception(f"Failed to load extension: {extension}")
    return bot


def main() -> None:
    settings = load_settings()
    if not settings.token:
        sys.exit(f"No bot token for {settings.mode} mode. Set it in .env.")

    log.info(f"Starting in {settings.mode} mode")
    create_bot().run(settings.token)


if __name__ == "__main__":
    main()
