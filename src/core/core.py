from nextcord.ext.commands import Bot, Cog


class BotCogs(Cog):
    def __init__(self, bot: Bot) -> None:
        self.bot = bot
