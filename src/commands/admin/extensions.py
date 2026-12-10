"""Admin-only extension management.

Security boundary: the runtime ``ADMIN_IDS`` check in
:func:`src.core.permissions.require_admin` — *not*
``default_member_permissions=administrator`` on the slash command,
which is only a Discord-side hint for the client UI and can be
changed by server admins. Every subcommand is decorated with
``@require_admin``; there is no per-command owner check here.

Extension names are validated twice: they must match a safe dotted
module pattern *and* be in the discoverable allowlist from
:func:`src.utils.extensions.walk_extensions`. Anything else gets a
generic ephemeral error. Failures are logged server-side with the full
exception; the user only ever sees a generic message (no ``{e}`` leak).
"""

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
    """Load, unload, reload, and list extensions — admins only."""

    def __init__(self, bot: commands.Bot) -> None:
        super().__init__(bot=bot)

    async def _manage_extension(
        self,
        interaction: nextcord.Interaction,
        action: Action,
        extension: str,
    ) -> None:
        """Validate and load/unload/reload one extension."""
        if not _EXTENSION_RE.fullmatch(extension) or not is_discoverable_extension(
            extension
        ):
            await interaction.response.send_message(
                "❌ That extension is not available.", ephemeral=True
            )
            return

        manage = {
            "load": self.bot.load_extension,
            "unload": self.bot.unload_extension,
            "reload": self.bot.reload_extension,
        }[action]
        try:
            manage(extension)
        except commands.ExtensionError:
            # Full detail goes to the server log only; the user sees a
            # generic message so internals / paths never leak to Discord.
            log.exception("Failed to %s extension %s", action, extension)
            await interaction.response.send_message(
                f"❌ Failed to {action} that extension.", ephemeral=True
            )
        else:
            past = _ACTION_PAST_TENSE[action]
            await interaction.response.send_message(
                f"✅ {past} `{extension}`", ephemeral=True
            )

    # The parent group. It has no body of its own — Discord requires a
    # callback, but it is never actually invoked once subcommands exist.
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
    """Load the Extensions management cog."""
    bot.add_cog(Extensions(bot))
