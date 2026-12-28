from collections.abc import Callable

import nextcord
from nextcord.ext import commands

from src.core.config import load_settings
from src.core.core import BotCogs
from src.core.permissions import require_admin
from src.log import log
from src.utils.extensions import walk_extensions


class Extensions(BotCogs):
    @nextcord.slash_command(
        name="extensions",
        description="Manage bot extensions (admin only)",
        guild_ids=load_settings().guild_ids,
        default_member_permissions=nextcord.Permissions(administrator=True),
    )
    async def extensions_group(self, interaction: nextcord.Interaction) -> None:
        pass

    @extensions_group.subcommand(name="load", description="Load an extension")
    @require_admin
    async def load(self, interaction: nextcord.Interaction, extension: str) -> None:
        await self._run(interaction, self.bot.load_extension, extension)

    @extensions_group.subcommand(name="unload", description="Unload an extension")
    @require_admin
    async def unload(self, interaction: nextcord.Interaction, extension: str) -> None:
        if extension == __name__:
            # Nothing could load it back without a restart.
            await interaction.response.send_message(
                "❌ The extension manager can't unload itself.", ephemeral=True
            )
            return
        await self._run(interaction, self.bot.unload_extension, extension)

    @extensions_group.subcommand(name="reload", description="Reload an extension")
    @require_admin
    async def reload(self, interaction: nextcord.Interaction, extension: str) -> None:
        await self._run(interaction, self.bot.reload_extension, extension)

    @extensions_group.subcommand(name="list", description="List all extensions")
    @require_admin
    async def list_all(self, interaction: nextcord.Interaction) -> None:
        lines = [
            f"{'🟢' if name in self.bot.extensions else '🔴'} `{name}`"
            for name in walk_extensions()
        ]
        await interaction.response.send_message("\n".join(lines), ephemeral=True)

    async def _run(
        self,
        interaction: nextcord.Interaction,
        action: Callable[[str], None],
        extension: str,
    ) -> None:
        # Updating Discord's command list can take longer than its 3-second limit.
        await interaction.response.defer(ephemeral=True)
        if extension not in walk_extensions():
            await interaction.followup.send("❌ That extension doesn't exist.")
            return

        try:
            action(extension)
            await self.bot.sync_all_application_commands()
        except Exception:
            # Whatever went wrong, the admin needs an answer.
            log.exception(f"{action.__name__} failed for {extension}")
            await interaction.followup.send("❌ That failed. Check the bot's log.")
        else:
            await interaction.followup.send(f"✅ Done: `{extension}`")


def setup(bot: commands.Bot) -> None:
    bot.add_cog(Extensions(bot))
