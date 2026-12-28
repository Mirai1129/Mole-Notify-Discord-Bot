from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import src.core.config as config_module
from src.core.config import load_settings

_ENV_KEYS = (
    "ENV_MODE",
    "MODE",
    "DISCORD_BOT_TOKEN",
    "DISCORD_BOT_TOKEN_BETA",
    "DISCORD_BOT_TOKEN_PROD",
)

_PROD = {
    "guild_ids": [111111],
    "admin_ids": [111111],
    "channels": {"voice_event_channel_id": 111111},
}
_BETA = {
    "guild_ids": [222222],
    "admin_ids": [222222],
    "channels": {"voice_event_channel_id": 222222},
}


class TestLoadSettings(unittest.TestCase):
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
        self._write_config({"prod": _PROD, "beta": _BETA})
        self._write_env("")

    def tearDown(self):
        load_settings.cache_clear()
        for key in _ENV_KEYS:
            os.environ.pop(key, None)
        os.environ.update(self._saved_env)
        super().tearDown()

    def _write_config(self, data):
        import yaml

        with self._config_path.open("w", encoding="utf-8") as handle:
            yaml.safe_dump(data, handle, sort_keys=False)

    def _write_env(self, text):
        self._env_path.write_text(text, encoding="utf-8")

    def _load(self, env=None):
        load_settings.cache_clear()
        if env is not None:
            self._write_env(env)
        return load_settings(self._config_path, self._env_path)

    def test_prod_loads_prod_section(self):
        settings = self._load("ENV_MODE=prod\nDISCORD_BOT_TOKEN=prod-token\n")
        self.assertEqual(settings.mode, "prod")
        self.assertTrue(settings.is_prod)
        self.assertFalse(settings.is_beta)
        self.assertEqual(settings.guild_ids, (111111,))
        self.assertEqual(settings.admin_ids, frozenset({111111}))
        self.assertEqual(settings.voice_event_channel_id, 111111)
        self.assertEqual(settings.discord_bot_token, "prod-token")
        self.assertTrue(settings.has_token)

    def test_beta_loads_beta_section(self):
        settings = self._load("ENV_MODE=beta\nDISCORD_BOT_TOKEN_BETA=beta-token\n")
        self.assertEqual(settings.mode, "beta")
        self.assertTrue(settings.is_beta)
        self.assertFalse(settings.is_prod)
        self.assertEqual(settings.guild_ids, (222222,))
        self.assertEqual(settings.admin_ids, frozenset({222222}))
        self.assertEqual(settings.voice_event_channel_id, 222222)
        self.assertEqual(settings.discord_bot_token, "beta-token")

    def test_env_mode_alias_mode(self):
        settings = self._load("MODE=beta\nDISCORD_BOT_TOKEN=x\n")
        self.assertEqual(settings.mode, "beta")

    def test_env_mode_takes_precedence_over_mode(self):
        settings = self._load("ENV_MODE=prod\nMODE=beta\nDISCORD_BOT_TOKEN=x\n")
        self.assertEqual(settings.mode, "prod")

    def test_default_mode_is_prod(self):
        settings = self._load("DISCORD_BOT_TOKEN=x\n")
        self.assertEqual(settings.mode, "prod")

    def test_mode_case_and_whitespace_normalised(self):
        settings = self._load("ENV_MODE=  BETA \nDISCORD_BOT_TOKEN=x\n")
        self.assertEqual(settings.mode, "beta")

    def test_invalid_mode_raises_value_error(self):
        self._write_env("ENV_MODE=staging\nDISCORD_BOT_TOKEN=x\n")
        load_settings.cache_clear()
        with self.assertRaises(ValueError):
            load_settings(self._config_path, self._env_path)

    def test_legacy_flat_config_loads_as_prod(self):
        self._write_config(_PROD)
        settings = self._load("DISCORD_BOT_TOKEN=x\n")
        self.assertEqual(settings.mode, "prod")
        self.assertEqual(settings.guild_ids, (111111,))
        self.assertEqual(settings.admin_ids, frozenset({111111}))
        self.assertEqual(settings.voice_event_channel_id, 111111)

    def test_legacy_flat_config_loads_under_beta_mode_too(self):
        self._write_config(_PROD)
        settings = self._load("ENV_MODE=beta\nDISCORD_BOT_TOKEN=x\n")
        self.assertEqual(settings.mode, "beta")
        self.assertEqual(settings.guild_ids, (111111,))

    def test_missing_mode_section_raises_value_error(self):
        self._write_config({"prod": _PROD})
        self._write_env("ENV_MODE=beta\nDISCORD_BOT_TOKEN=x\n")
        load_settings.cache_clear()
        with self.assertRaises(ValueError):
            load_settings(self._config_path, self._env_path)

    def test_missing_config_file_raises_file_not_found(self):
        missing = Path(self._tempdir.name) / "nope.yaml"
        load_settings.cache_clear()
        with self.assertRaises(FileNotFoundError):
            load_settings(missing, self._env_path)

    def test_duplicate_admin_ids_rejected(self):
        bad = dict(_PROD, admin_ids=[111111, 111111])
        self._write_config({"prod": bad, "beta": _BETA})
        load_settings.cache_clear()
        with self.assertRaises(ValueError):
            load_settings(self._config_path, self._env_path)

    def test_duplicate_guild_ids_rejected(self):
        bad = dict(_PROD, guild_ids=[111111, 111111])
        self._write_config({"prod": bad, "beta": _BETA})
        load_settings.cache_clear()
        with self.assertRaises(ValueError):
            load_settings(self._config_path, self._env_path)

    def test_non_positive_admin_id_rejected(self):
        bad = dict(_PROD, admin_ids=[0])
        self._write_config({"prod": bad, "beta": _BETA})
        load_settings.cache_clear()
        with self.assertRaises(ValueError):
            load_settings(self._config_path, self._env_path)

    def test_zero_guild_id_rejected(self):
        bad = dict(_PROD, guild_ids=[-5])
        self._write_config({"prod": bad, "beta": _BETA})
        load_settings.cache_clear()
        with self.assertRaises(ValueError):
            load_settings(self._config_path, self._env_path)

    def test_bool_id_rejected(self):
        bad = dict(_PROD, admin_ids=[True])
        self._write_config({"prod": bad, "beta": _BETA})
        load_settings.cache_clear()
        with self.assertRaises(ValueError):
            load_settings(self._config_path, self._env_path)

    def test_non_list_ids_rejected(self):
        bad = dict(_PROD, admin_ids=111111)
        self._write_config({"prod": bad, "beta": _BETA})
        load_settings.cache_clear()
        with self.assertRaises(ValueError):
            load_settings(self._config_path, self._env_path)

    def test_missing_channels_raises_value_error(self):
        bad = {"guild_ids": [111111], "admin_ids": [111111]}
        self._write_config({"prod": bad, "beta": _BETA})
        load_settings.cache_clear()
        with self.assertRaises(ValueError):
            load_settings(self._config_path, self._env_path)

    def test_missing_voice_channel_id_raises_value_error(self):
        bad = dict(_PROD, channels={})
        self._write_config({"prod": bad, "beta": _BETA})
        load_settings.cache_clear()
        with self.assertRaises(ValueError):
            load_settings(self._config_path, self._env_path)

    def test_prod_token_prefers_prod_var(self):
        settings = self._load(
            "DISCORD_BOT_TOKEN=generic\nDISCORD_BOT_TOKEN_PROD=prod-only\n"
        )
        self.assertEqual(settings.discord_bot_token, "prod-only")
        self.assertEqual(settings.token_env_var, "DISCORD_BOT_TOKEN_PROD")

    def test_beta_token_prefers_beta_var(self):
        settings = self._load(
            "ENV_MODE=beta\n"
            "DISCORD_BOT_TOKEN=generic\n"
            "DISCORD_BOT_TOKEN_BETA=beta-only\n"
        )
        self.assertEqual(settings.discord_bot_token, "beta-only")
        self.assertEqual(settings.token_env_var, "DISCORD_BOT_TOKEN_BETA")

    def test_prod_token_falls_back_to_generic_token(self):
        settings = self._load("DISCORD_BOT_TOKEN=generic\n")
        self.assertEqual(settings.discord_bot_token, "generic")

    def test_beta_token_does_not_fall_back_to_generic_token(self):
        settings = self._load("ENV_MODE=beta\nDISCORD_BOT_TOKEN=generic\n")
        self.assertEqual(settings.discord_bot_token, "")
        self.assertFalse(settings.has_token)

    def test_missing_token_has_token_false(self):
        settings = self._load("")
        self.assertEqual(settings.discord_bot_token, "")
        self.assertFalse(settings.has_token)

    def test_token_is_stripped(self):
        settings = self._load("DISCORD_BOT_TOKEN=  spaced-token  \n")
        self.assertEqual(settings.discord_bot_token, "spaced-token")

    def test_load_settings_is_cached(self):
        self._write_env("DISCORD_BOT_TOKEN=x\n")
        first = load_settings(self._config_path, self._env_path)
        second = load_settings(self._config_path, self._env_path)
        self.assertIs(first, second)

    def test_lazy_compat_names_return_selected_mode_values(self):
        self._write_env("ENV_MODE=beta\nDISCORD_BOT_TOKEN_BETA=beta-token\n")
        load_settings.cache_clear()
        with (
            mock.patch.object(config_module, "_DEFAULT_CONFIG_PATH", self._config_path),
            mock.patch.object(config_module, "_DEFAULT_ENV_PATH", self._env_path),
        ):
            self.assertEqual(config_module.ADMIN_IDS, frozenset({222222}))
            self.assertEqual(config_module.GUILD_IDS, (222222,))
            self.assertEqual(config_module.MODE, "beta")
            self.assertEqual(config_module.VOICE_EVENT_CHANNEL_ID, 222222)
            self.assertEqual(config_module.DISCORD_BOT_TOKEN, "beta-token")


if __name__ == "__main__":
    unittest.main()
