import nextcord
from nextcord.ext import commands

from src.core.config import load_settings
from src.core.core import BotCogs

GUILD_IDS = load_settings().guild_ids


class GeneralCommand(BotCogs, name="General"):
    @nextcord.slash_command(description="Show the bot's latency", guild_ids=GUILD_IDS)
    async def ping(self, interaction: nextcord.Interaction) -> None:
        await interaction.response.send_message(
            f"Pong! {self.bot.latency * 1000:.2f} ms", ephemeral=True
        )

    @nextcord.slash_command(description="對不起，不行", guild_ids=GUILD_IDS)
    async def sorry(self, interaction: nextcord.Interaction) -> None:
        await interaction.response.send_message("對不起，不行")


def setup(bot: commands.Bot) -> None:
    bot.add_cog(GeneralCommand(bot))
