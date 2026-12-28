from functools import wraps

from src.core.config import load_settings
from src.log import log


def require_admin(command):
    """Only let users listed in admin_ids run this command."""

    @wraps(command)
    async def wrapper(self, interaction, *args, **kwargs):
        if interaction.user.id in load_settings().admin_ids:
            return await command(self, interaction, *args, **kwargs)

        log.warning(f"Denied admin command for user {interaction.user.id}")
        await interaction.response.send_message(
            "❌ You're not allowed to use this command.", ephemeral=True
        )

    return wrapper
