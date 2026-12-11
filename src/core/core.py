from __future__ import annotations

from nextcord.ext import commands

__all__ = ["BotCogs"]


class BotCogs(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        super().__init__()
        self.bot = bot
