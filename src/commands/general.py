from __future__ import annotations

import nextcord
from nextcord.ext import commands

from src.core.config import load_settings
from src.core.core import BotCogs

__all__ = ["GeneralCommand", "setup"]

_GUILD_IDS = list(load_settings().guild_ids)


class GeneralCommand(BotCogs, name="General"):
    def __init__(self, bot: commands.Bot) -> None:
        super().__init__(bot=bot)

    @nextcord.slash_command(description="Show the bot's latency", guild_ids=_GUILD_IDS)
    async def ping(self, interaction: nextcord.Interaction) -> None:
        await interaction.response.send_message(
            f"Pong! {self.bot.latency * 1000:.2f} ms", ephemeral=True
        )

    @nextcord.slash_command(description="對不起，不行", guild_ids=_GUILD_IDS)
    async def sorry(self, interaction: nextcord.Interaction) -> None:
        await interaction.response.send_message("對不起，不行")


def setup(bot: commands.Bot) -> None:
    bot.add_cog(GeneralCommand(bot))
