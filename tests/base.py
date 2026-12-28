import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import yaml

from src.core import config

PROD = {
    "guild_ids": [111],
    "admin_ids": [1],
    "channels": {"voice_event_channel_id": 10},
}
BETA = {
    "guild_ids": [222],
    "admin_ids": [2],
    "channels": {"voice_event_channel_id": 20},
}


class BotTestCase(unittest.IsolatedAsyncioTestCase):
    """Run each test with its own config.yaml and .env, never the real ones."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

        clean_env = {
            name: value
            for name, value in os.environ.items()
            if name != "ENV_MODE" and not name.startswith("DISCORD_BOT_TOKEN")
        }
        for patch in (
            mock.patch.object(config, "ROOT", self.folder),
            mock.patch.dict(os.environ, clean_env, clear=True),
        ):
            patch.start()
            self.addCleanup(patch.stop)

        self.addCleanup(config.load_settings.cache_clear)
        self.configure()

    def configure(self, data=None, env="DISCORD_BOT_TOKEN=prod-token"):
        config.load_settings.cache_clear()
        data = data or {"prod": PROD, "beta": BETA}
        (self.folder / "config.yaml").write_text(yaml.safe_dump(data), encoding="utf-8")
        (self.folder / ".env").write_text(env, encoding="utf-8")


def make_interaction(user_id):
    interaction = mock.MagicMock()
    interaction.user.id = user_id
    interaction.response.send_message = mock.AsyncMock()
    interaction.response.defer = mock.AsyncMock()
    interaction.followup.send = mock.AsyncMock()
    return interaction
