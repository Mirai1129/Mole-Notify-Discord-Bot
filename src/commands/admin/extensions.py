from __future__ import annotations

import logging
import re
from typing import Literal

import nextcord
from nextcord.ext import commands

from src.core.config import load_settings
from src.core.core import BotCogs
from src.core.permissions import require_admin
from src.utils.extensions import is_discoverable_extension, walk_extensions

__all__ = ["Extensions", "setup"]

log = logging.getLogger(__name__)

_EXTENSION_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_.]*$")
Action = Literal["load", "unload", "reload"]
_ACTION_PAST_TENSE = {"load": "Loaded", "unload": "Unloaded", "reload": "Reloaded"}


class Extensions(BotCogs, name="Extensions"):
    def __init__(self, bot: commands.Bot) -> None:
        super().__init__(bot=bot)

    async def _manage_extension(
        self,
        interaction: nextcord.Interaction,
        action: Action,
        extension: str,
    ) -> None:
        if not _EXTENSION_RE.fullmatch(extension) or not is_discoverable_extension(
            extension
        ):
            await interaction.response.send_message(
                "❌ That extension is not available.", ephemeral=True
            )
            return

        # Unloading this cog would remove the only command that can load it back.
        if action == "unload" and extension == __name__:
            await interaction.response.send_message(
                "❌ The extension manager can't unload itself.", ephemeral=True
            )
            return

        manage = {
            "load": self.bot.load_extension,
            "unload": self.bot.unload_extension,
            "reload": self.bot.reload_extension,
        }[action]
        # Syncing with Discord can take longer than the 3-second reply limit.
        await interaction.response.defer(ephemeral=True)
        try:
            manage(extension)
        except commands.ExtensionError:
            log.exception("Failed to %s extension %s", action, extension)
            await interaction.followup.send(
                f"❌ Failed to {action} that extension.", ephemeral=True
            )
            return

        message = f"✅ {_ACTION_PAST_TENSE[action]} `{extension}`"
        if not await self._sync_commands():
            message += "\n⚠️ Discord's command list could not be updated."
        await interaction.followup.send(message, ephemeral=True)

    async def _sync_commands(self) -> bool:
        synced = True
        # Without configured guilds the commands are global, synced with None.
        for guild_id in load_settings().guild_ids or (None,):
            try:
                await self.bot.sync_application_commands(guild_id=guild_id)
            except nextcord.HTTPException:
                log.exception("Failed to sync commands for guild %s", guild_id)
                synced = False
        return synced

    @nextcord.slash_command(
        name="extensions",
        description="Manage bot extensions (admin only)",
        guild_ids=list(load_settings().guild_ids),
        default_member_permissions=nextcord.Permissions(administrator=True),
    )
    async def extensions_group(self, interaction: nextcord.Interaction) -> None:
        pass

    @extensions_group.subcommand(name="load", description="Load an extension")
    @require_admin
    async def load_command(
        self, interaction: nextcord.Interaction, extension: str
    ) -> None:
        await self._manage_extension(interaction, "load", extension)

    @extensions_group.subcommand(name="unload", description="Unload an extension")
    @require_admin
    async def unload_command(
        self, interaction: nextcord.Interaction, extension: str
    ) -> None:
        await self._manage_extension(interaction, "unload", extension)

    @extensions_group.subcommand(name="reload", description="Reload an extension")
    @require_admin
    async def reload_command(
        self, interaction: nextcord.Interaction, extension: str
    ) -> None:
        await self._manage_extension(interaction, "reload", extension)

    @extensions_group.subcommand(
        name="list", description="List all discoverable extensions"
    )
    @require_admin
    async def list_command(self, interaction: nextcord.Interaction) -> None:
        loaded = set(self.bot.extensions)
        lines = [
            f"{'🟢' if ext in loaded else '🔴'} `{ext}`" for ext in walk_extensions()
        ]
        await interaction.response.send_message(
            "\n".join(lines) or "No extensions found.", ephemeral=True
        )


def setup(bot: commands.Bot) -> None:
    bot.add_cog(Extensions(bot))
