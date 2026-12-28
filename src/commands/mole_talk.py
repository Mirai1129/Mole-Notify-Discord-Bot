import nextcord
from nextcord.ext import commands

from src.core.config import load_settings
from src.core.core import BotCogs


class MoleTalkCommand(BotCogs):
    @nextcord.slash_command(description="摩爾對話", guild_ids=load_settings().guild_ids)
    async def mole_talk(self, interaction: nextcord.Interaction) -> None:
        await interaction.response.send_message("對不起，不行")


def setup(bot: commands.Bot) -> None:
    bot.add_cog(MoleTalkCommand(bot))
