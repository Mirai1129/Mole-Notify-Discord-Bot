from __future__ import annotations

import logging
from datetime import UTC, datetime

import nextcord
from nextcord.ext import commands

from src.core.config import load_settings
from src.core.core import BotCogs

__all__ = ["Event", "setup"]

log = logging.getLogger(__name__)


def _build_voice_embed(
    member: nextcord.Member,
    before: nextcord.VoiceState,
    after: nextcord.VoiceState,
) -> nextcord.Embed | None:
    if before.channel == after.channel:
        return None

    if before.channel is None and after.channel is not None:
        description = f"進入 {after.channel.mention}"
        color = nextcord.Color.green()
    elif after.channel is None and before.channel is not None:
        description = f"離開 {before.channel.mention}"
        color = nextcord.Color.red()
    elif before.channel is not None and after.channel is not None:
        description = f"{before.channel.mention} → {after.channel.mention}"
        color = nextcord.Color.blue()
    else:
        return None

    embed = nextcord.Embed(
        description=description,
        color=color,
        timestamp=datetime.now(UTC),
    )
    avatar_url = member.display_avatar.url if member.display_avatar else None
    embed.set_author(name=member.display_name, icon_url=avatar_url)
    return embed


class Event(BotCogs):
    def __init__(self, bot: commands.Bot) -> None:
        super().__init__(bot=bot)

    @commands.Cog.listener()
    async def on_voice_state_update(
        self,
        member: nextcord.Member,
        before: nextcord.VoiceState,
        after: nextcord.VoiceState,
    ) -> None:
        embed = _build_voice_embed(member, before, after)
        if embed is None:
            return

        settings = load_settings()
        channel = self.bot.get_channel(settings.voice_event_channel_id)
        if channel is None:
            log.warning(
                "Voice event text channel %s not found",
                settings.voice_event_channel_id,
            )
            return
        if not isinstance(channel, nextcord.TextChannel):
            log.warning(
                "Voice event channel %s is not a text channel",
                settings.voice_event_channel_id,
            )
            return

        # Without configured guilds, only report the channel's own server.
        allowed_guild_ids = settings.guild_ids or (channel.guild.id,)
        if member.guild.id not in allowed_guild_ids:
            return

        try:
            await channel.send(embed=embed)
        except nextcord.HTTPException:
            log.exception("Failed to send voice event embed")


def setup(bot: commands.Bot) -> None:
    bot.add_cog(Event(bot))
