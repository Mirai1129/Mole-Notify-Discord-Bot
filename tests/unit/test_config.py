import os
from unittest import mock

from src.core import config
from tests.base import BETA, PROD, BotTestCase


class TestReadMode(BotTestCase):
    def read_mode(self, value):
        with mock.patch.dict(os.environ, ENV_MODE=value):
            return config.read_mode()

    def test_prod_is_the_default(self):
        self.assertEqual(config.read_mode(), "prod")
        self.assertEqual(self.read_mode(""), "prod")

    def test_case_and_spaces_are_ignored(self):
        self.assertEqual(self.read_mode(" BETA "), "beta")

    def test_unknown_mode_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "staging"):
            self.read_mode("staging")


class TestReadToken(BotTestCase):
    def read_token(self, mode, **env):
        with mock.patch.dict(os.environ, env):
            return config.read_token(mode)

    def test_prod_prefers_its_own_token(self):
        token = self.read_token(
            "prod", DISCORD_BOT_TOKEN="shared", DISCORD_BOT_TOKEN_PROD="own"
        )
        self.assertEqual(token, "own")

    def test_prod_falls_back_to_the_shared_token(self):
        self.assertEqual(self.read_token("prod", DISCORD_BOT_TOKEN="shared"), "shared")

    def test_beta_uses_its_own_token(self):
        self.assertEqual(self.read_token("beta", DISCORD_BOT_TOKEN_BETA="own"), "own")

    def test_beta_never_uses_the_shared_token(self):
        self.assertEqual(self.read_token("beta", DISCORD_BOT_TOKEN="shared"), "")

    def test_missing_token_is_empty(self):
        self.assertEqual(self.read_token("prod"), "")


class TestReadConfig(BotTestCase):
    def test_section_of_the_mode_is_returned(self):
        self.assertEqual(config.read_config("prod"), PROD)
        self.assertEqual(config.read_config("beta"), BETA)

    def test_file_without_sections_only_works_for_prod(self):
        self.configure(PROD)
        self.assertEqual(config.read_config("prod"), PROD)
        with self.assertRaisesRegex(ValueError, "beta"):
            config.read_config("beta")

    def test_missing_section_is_rejected(self):
        self.configure({"beta": BETA})
        with self.assertRaisesRegex(ValueError, "prod"):
            config.read_config("prod")

    def test_empty_file_is_rejected(self):
        (self.folder / "config.yaml").write_text("")
        with self.assertRaises(ValueError):
            config.read_config("prod")

    def test_missing_file_is_reported(self):
        (self.folder / "config.yaml").unlink()
        with self.assertRaises(FileNotFoundError):
            config.read_config("prod")


class TestCheckId(BotTestCase):
    def test_id_is_returned(self):
        self.assertEqual(config.check_id("guild_ids", 111), 111)

    def test_anything_else_is_rejected(self):
        for value in (None, "111", 1.5, True, 0, -1):
            with (
                self.subTest(value=value),
                self.assertRaisesRegex(ValueError, "guild_ids"),
            ):
                config.check_id("guild_ids", value)


class TestCheckIds(BotTestCase):
    def test_list_is_returned(self):
        self.assertEqual(config.check_ids("admin_ids", [1, 2]), [1, 2])
        self.assertEqual(config.check_ids("admin_ids", []), [])

    def test_single_id_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "admin_ids"):
            config.check_ids("admin_ids", 1)

    def test_bad_id_in_the_list_is_rejected(self):
        with self.assertRaises(ValueError):
            config.check_ids("admin_ids", [1, "2"])


class TestLoadSettings(BotTestCase):
    def test_env_and_config_are_combined(self):
        self.configure(env="ENV_MODE=beta\nDISCORD_BOT_TOKEN_BETA=beta-token")
        self.assertEqual(
            config.load_settings(),
            config.Settings(
                mode="beta",
                admin_ids=[2],
                guild_ids=[222],
                voice_event_channel_id=20,
                token="beta-token",
            ),
        )

    def test_id_lists_are_optional(self):
        self.configure({"channels": PROD["channels"]})
        self.assertEqual(config.load_settings().admin_ids, [])
        self.assertEqual(config.load_settings().guild_ids, [])

    def test_voice_channel_is_required(self):
        for channels in (None, {}, [10]):
            with self.subTest(channels=channels):
                self.configure(PROD | {"channels": channels})
                with self.assertRaisesRegex(ValueError, "voice_event_channel_id"):
                    config.load_settings()

    def test_files_are_read_once(self):
        self.assertIs(config.load_settings(), config.load_settings())

    def test_token_is_hidden_when_printed(self):
        self.assertNotIn("prod-token", repr(config.load_settings()))
