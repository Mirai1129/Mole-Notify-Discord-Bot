"""User commands — available to everyone, no admin check needed.

Everyone is a user by default (see ``src.core.permissions``), so no
permission guard belongs here. The debug ``test_message`` command was
removed: it leaked internal config details to Discord.
"""

from __future__ import annotations

import nextcord
from nextcord.ext import commands

from src.core.config import load_settings
from src.core.core import BotCogs

__all__ = ["GeneralCommand", "setup"]

# nextcord expects a list for guild_ids; Settings keeps a tuple.
_GUILD_IDS = list(load_settings().guild_ids)


class GeneralCommand(BotCogs, name="General"):
    """General-purpose commands."""

    def __init__(self, bot: commands.Bot) -> None:
        super().__init__(bot=bot)

    @nextcord.slash_command(guild_ids=_GUILD_IDS)
    async def ping(self, interaction: nextcord.Interaction) -> None:
        """Reply with the bot's latency (ephemeral)."""
        await interaction.response.send_message(
            f"Pong! {self.bot.latency * 1000:.2f} ms", ephemeral=True
        )

    @nextcord.slash_command(description="對不起，不行", guild_ids=_GUILD_IDS)
    async def sorry(self, interaction: nextcord.Interaction) -> None:
        """Reply with a polite refusal."""
        await interaction.response.send_message("對不起，不行")


def setup(bot: commands.Bot) -> None:
    """Load the General cog."""
    bot.add_cog(GeneralCommand(bot))
