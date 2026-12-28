from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import nextcord

import src.core.config as config_module
from src.core.config import load_settings
from src.core.permissions import is_admin, is_user
from src.main import create_bot, load_extensions

_ENV_KEYS = (
    "ENV_MODE",
    "MODE",
    "DISCORD_BOT_TOKEN",
    "DISCORD_BOT_TOKEN_BETA",
    "DISCORD_BOT_TOKEN_PROD",
)

EXPECTED_EXTENSIONS = {
    "src.commands.admin.extensions",
    "src.commands.general",
    "src.commands.mole_talk",
    "src.events.event",
}

EXPECTED_COGS = {"General", "MoleTalkCommand", "Event", "Extensions"}


class TestEndToEndSmoke(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        super().setUp()
        self._saved_env = {
            key: os.environ[key] for key in _ENV_KEYS if key in os.environ
        }
        for key in _ENV_KEYS:
            os.environ.pop(key, None)
        self._tempdir = tempfile.TemporaryDirectory()
        self.addCleanup(self._tempdir.cleanup)
        self._config_path = Path(self._tempdir.name) / "config.yaml"
        self._env_path = Path(self._tempdir.name) / ".env"
        import yaml

        with self._config_path.open("w", encoding="utf-8") as handle:
            yaml.safe_dump(
                {
                    "prod": {
                        "guild_ids": [111111],
                        "admin_ids": [111111],
                        "channels": {"voice_event_channel_id": 111111},
                    },
                    "beta": {
                        "guild_ids": [222222],
                        "admin_ids": [222222],
                        "channels": {"voice_event_channel_id": 222222},
                    },
                },
                handle,
                sort_keys=False,
            )
        self._env_path.write_text(
            "DISCORD_BOT_TOKEN=shared-token\n"
            "DISCORD_BOT_TOKEN_PROD=prod-token\n"
            "DISCORD_BOT_TOKEN_BETA=beta-token\n",
            encoding="utf-8",
        )
        self._patcher = mock.patch.multiple(
            config_module,
            _DEFAULT_CONFIG_PATH=self._config_path,
            _DEFAULT_ENV_PATH=self._env_path,
        )
        self._patcher.start()
        self.addCleanup(self._patcher.stop)
        load_settings.cache_clear()
        self.addCleanup(load_settings.cache_clear)

    def tearDown(self):
        for key in _ENV_KEYS:
            os.environ.pop(key, None)
        os.environ.update(self._saved_env)
        super().tearDown()

    def _load_bot(self):
        bot = create_bot()
        load_extensions(bot)
        return bot

    def test_prod_settings_and_bot_load_all_extensions(self):
        settings = load_settings()
        self.assertEqual(settings.mode, "prod")
        self.assertEqual(settings.discord_bot_token, "prod-token")
        self.assertEqual(settings.admin_ids, frozenset({111111}))
        bot = self._load_bot()
        self.assertEqual(set(bot.extensions), EXPECTED_EXTENSIONS)
        cog_names = {cog.qualified_name for cog in bot.cogs.values()}
        self.assertEqual(cog_names, EXPECTED_COGS)

    def test_beta_settings_and_bot_load_all_extensions(self):
        os.environ["ENV_MODE"] = "beta"
        load_settings.cache_clear()
        settings = load_settings()
        self.assertEqual(settings.mode, "beta")
        self.assertEqual(settings.discord_bot_token, "beta-token")
        self.assertEqual(settings.admin_ids, frozenset({222222}))
        self.assertTrue(is_admin(222222))
        self.assertFalse(is_admin(111111))
        bot = self._load_bot()
        self.assertEqual(set(bot.extensions), EXPECTED_EXTENSIONS)

    def test_admin_cog_and_user_cogs_are_present(self):
        bot = self._load_bot()
        extensions_cog = bot.get_cog("Extensions")
        self.assertIsNotNone(extensions_cog)
        self.assertTrue(hasattr(extensions_cog, "load_command"))
        self.assertTrue(hasattr(extensions_cog, "unload_command"))
        self.assertTrue(hasattr(extensions_cog, "reload_command"))
        self.assertTrue(hasattr(extensions_cog, "list_command"))
        self.assertIsNotNone(bot.get_cog("General"))
        self.assertIsNotNone(bot.get_cog("MoleTalkCommand"))
        self.assertIsNotNone(bot.get_cog("Event"))

    def test_permissions_split_holds_after_bot_load(self):
        self._load_bot()
        self.assertTrue(is_admin(111111))
        self.assertFalse(is_admin(222222))
        self.assertTrue(is_user(111111))
        self.assertTrue(is_user(222222))

    def _interaction(self):
        interaction = mock.MagicMock()
        interaction.response.send_message = mock.AsyncMock()
        interaction.response.defer = mock.AsyncMock()
        interaction.followup.send = mock.AsyncMock()
        return interaction

    async def test_extension_manager_cannot_unload_itself(self):
        bot = self._load_bot()
        cog = bot.get_cog("Extensions")
        interaction = self._interaction()
        name = "src.commands.admin.extensions"
        await cog._manage_extension(interaction, "unload", name)
        self.assertIn(name, bot.extensions)
        sent = interaction.response.send_message.await_args.args[0]
        self.assertIn("can't unload itself", sent)

    async def test_other_extensions_can_still_be_unloaded(self):
        bot = self._load_bot()
        bot.sync_application_commands = mock.AsyncMock()
        cog = bot.get_cog("Extensions")
        interaction = self._interaction()
        await cog._manage_extension(interaction, "unload", "src.commands.general")
        self.assertNotIn("src.commands.general", bot.extensions)
        interaction.response.defer.assert_awaited_once_with(ephemeral=True)
        bot.sync_application_commands.assert_awaited_once_with(guild_id=111111)
        sent = interaction.followup.send.await_args.args[0]
        self.assertEqual(sent, "✅ Unloaded `src.commands.general`")

    async def test_failed_command_sync_is_reported(self):
        bot = self._load_bot()
        response = mock.Mock(status=500, reason="error")
        bot.sync_application_commands = mock.AsyncMock(
            side_effect=nextcord.HTTPException(response, "boom")
        )
        cog = bot.get_cog("Extensions")
        interaction = self._interaction()
        await cog._manage_extension(interaction, "reload", "src.commands.general")
        self.assertIn("src.commands.general", bot.extensions)
        sent = interaction.followup.send.await_args.args[0]
        self.assertIn("could not be updated", sent)

    async def test_failed_action_does_not_sync(self):
        bot = self._load_bot()
        bot.sync_application_commands = mock.AsyncMock()
        cog = bot.get_cog("Extensions")
        interaction = self._interaction()
        await cog._manage_extension(interaction, "load", "src.commands.general")
        bot.sync_application_commands.assert_not_called()
        sent = interaction.followup.send.await_args.args[0]
        self.assertIn("Failed to load", sent)

    def test_settings_repr_hides_token(self):
        self.assertNotIn("prod-token", repr(load_settings()))

    def test_bot_is_not_running(self):
        bot = self._load_bot()
        self.assertIsNone(bot.ws)
        self.assertIsNone(bot.user)
        self.assertFalse(bot.is_ready())


if __name__ == "__main__":
    unittest.main()
