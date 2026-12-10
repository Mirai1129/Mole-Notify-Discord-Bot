"""User commands — available to everyone, no admin check needed."""

from __future__ import annotations

import nextcord
from nextcord.ext import commands

from src.core.config import load_settings
from src.core.core import BotCogs

__all__ = ["MoleTalkCommand", "setup"]

# nextcord expects a list for guild_ids; Settings keeps a tuple.
_GUILD_IDS = list(load_settings().guild_ids)


class MoleTalkCommand(BotCogs):
    """Mole talk commands."""

    def __init__(self, bot: commands.Bot) -> None:
        super().__init__(bot=bot)

    @nextcord.slash_command(description="摩爾對話", guild_ids=_GUILD_IDS)
    async def mole_talk(self, interaction: nextcord.Interaction) -> None:
        """Reply to a mole-talk request."""
        await interaction.response.send_message("對不起，不行")


def setup(bot: commands.Bot) -> None:
    """Load the MoleTalk cog."""
    bot.add_cog(MoleTalkCommand(bot))
