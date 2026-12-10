"""Shared cog base class."""

from __future__ import annotations

from nextcord.ext import commands

__all__ = ["BotCogs"]


class BotCogs(commands.Cog):
    """Base cog holding a reference to the bot.

    Subclasses declare their display name via the ``Cog`` metaclass
    keyword, e.g. ``class GeneralCommand(BotCogs, name="General")``.
    """

    def __init__(self, bot: commands.Bot) -> None:
        super().__init__()
        self.bot = bot
