from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import nextcord
from nextcord.ext import commands

import src.core.config as config_module
import src.main as main_module
from src.core.config import Settings, load_settings
from src.main import _build_intents, create_bot, load_extensions, main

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


class _SettingsCase(unittest.TestCase):
    def setUp(self):
        super().setUp()
        self._saved_env = {
            key: os.environ[key] for key in _ENV_KEYS if key in os.environ
        }
        for key in _ENV_KEYS:
            os.environ.pop(key, None)
        self._tempdir = tempfile.TemporaryDirectory()
        self.addCleanup(self._tempdir.cleanup)
        config_path = Path(self._tempdir.name) / "config.yaml"
        env_path = Path(self._tempdir.name) / ".env"
        import yaml

        with config_path.open("w", encoding="utf-8") as handle:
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
        env_path.write_text("DISCORD_BOT_TOKEN=dummy\n", encoding="utf-8")
        self._patcher = mock.patch.multiple(
            config_module,
            _DEFAULT_CONFIG_PATH=config_path,
            _DEFAULT_ENV_PATH=env_path,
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


class TestBuildIntents(_SettingsCase):
    def test_guilds_and_voice_states_enabled(self):
        intents = _build_intents()
        self.assertTrue(intents.guilds)
        self.assertTrue(intents.voice_states)

    def test_privileged_and_message_intents_disabled(self):
        intents = _build_intents()
        self.assertFalse(intents.members)
        self.assertFalse(intents.presences)
        self.assertFalse(intents.message_content)

    def test_intents_are_not_all(self):
        self.assertNotEqual(_build_intents(), nextcord.Intents.all())


class TestCreateBot(_SettingsCase):
    def test_create_bot_returns_bot(self):
        bot = create_bot()
        self.assertIsInstance(bot, commands.Bot)

    def test_create_bot_uses_least_privilege_intents(self):
        bot = create_bot()
        self.assertTrue(bot.intents.guilds)
        self.assertTrue(bot.intents.voice_states)
        self.assertFalse(bot.intents.members)
        self.assertFalse(bot.intents.message_content)


class TestLoadExtensions(_SettingsCase):
    def test_load_extensions_loads_all_four(self):
        bot = create_bot()
        load_extensions(bot)
        self.assertEqual(set(bot.extensions), EXPECTED_EXTENSIONS)

    def test_load_extensions_registers_user_and_admin_cogs(self):
        bot = create_bot()
        load_extensions(bot)
        self.assertIsNotNone(bot.get_cog("General"))
        self.assertIsNotNone(bot.get_cog("MoleTalkCommand"))
        self.assertIsNotNone(bot.get_cog("Event"))
        self.assertIsNotNone(bot.get_cog("Extensions"))

    def test_load_extensions_failure_is_isolated(self):
        bot = create_bot()
        with mock.patch.object(
            bot,
            "load_extension",
            side_effect=commands.ExtensionError("boom", name="src.commands.general"),
        ):
            load_extensions(bot)
        self.assertEqual(bot.extensions, {})


class TestMain(_SettingsCase):
    def _settings_without_token(self):
        return Settings(
            mode="prod",
            token_env_var="DISCORD_BOT_TOKEN_PROD",
            admin_ids=frozenset({111111}),
            guild_ids=(111111,),
            voice_event_channel_id=111111,
            discord_bot_token="",
        )

    def _settings_with_token(self):
        return Settings(
            mode="prod",
            token_env_var="DISCORD_BOT_TOKEN_PROD",
            admin_ids=frozenset({111111}),
            guild_ids=(111111,),
            voice_event_channel_id=111111,
            discord_bot_token="dummy-token",
        )

    def test_main_returns_two_on_missing_token(self):
        with mock.patch.object(
            main_module, "load_settings", return_value=self._settings_without_token()
        ):
            self.assertEqual(main(), 2)

    def test_main_runs_bot_and_returns_zero_on_valid_token(self):
        bot = mock.MagicMock()
        with (
            mock.patch.object(
                main_module, "load_settings", return_value=self._settings_with_token()
            ),
            mock.patch.object(main_module, "create_bot", return_value=bot),
            mock.patch.object(main_module, "load_extensions") as load,
        ):
            self.assertEqual(main(), 0)
        load.assert_called_once_with(bot)
        bot.run.assert_called_once_with("dummy-token")


if __name__ == "__main__":
    unittest.main()
