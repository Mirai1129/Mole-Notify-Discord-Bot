from datetime import UTC, datetime

import nextcord
from nextcord.ext import commands

from src.core.config import load_settings
from src.core.core import BotCogs
from src.log import log


class Event(BotCogs):
    @commands.Cog.listener()
    async def on_voice_state_update(
        self,
        member: nextcord.Member,
        before: nextcord.VoiceState,
        after: nextcord.VoiceState,
    ) -> None:
        if before.channel == after.channel:
            return

        settings = load_settings()
        channel = self.bot.get_channel(settings.voice_event_channel_id)
        if not isinstance(channel, nextcord.TextChannel):
            log.warning(f"No text channel with ID {settings.voice_event_channel_id}")
            return

        # Without configured guilds, only report the channel's own server.
        if member.guild.id not in (settings.guild_ids or [channel.guild.id]):
            return

        if before.channel is None:
            description = f"進入 {after.channel.mention}"
            color = nextcord.Color.green()
        elif after.channel is None:
            description = f"離開 {before.channel.mention}"
            color = nextcord.Color.red()
        else:
            description = f"{before.channel.mention} → {after.channel.mention}"
            color = nextcord.Color.blue()

        embed = nextcord.Embed(
            description=description, color=color, timestamp=datetime.now(UTC)
        )
        embed.set_author(name=member.display_name, icon_url=member.display_avatar.url)
        try:
            await channel.send(embed=embed)
        except nextcord.HTTPException:
            log.exception("Failed to send voice event embed")


def setup(bot: commands.Bot) -> None:
    bot.add_cog(Event(bot))
